import hashlib
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.answering.service import AbstainReason, Answer, AnswerOptions
from app.providers.embeddings import EmbeddingProvider
from app.providers.ratelimit import TokenBudget, estimate_tokens
from app.providers.rerank import Reranker
from app.retrieval.dense import Hit
from app.retrieval.retriever import Candidate
from eval import answers
from eval.answers import AnswerRecord, parse_verdicts, split_sentences, summarize
from eval.llm_cache import OUTPUT_TOKENS, CachedLLM
from eval.run import Question


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("One. Two? Three! Four.No break", ["One.", "Two?", "Three!", "Four.No break"]),
        ("Start\n- Dash\n  * Star\n12. Number", ["Start", "Dash", "Star", "Number"]),
        ("First.[1][2] Second? [3] Third.", ["First.[1][2]", "Second? [3]", "Third."]),
        ("First.\n\n[1] [2]", ["First.\n\n[1] [2]"]),
        (
            "It is 3.8, e.g. stable, i.e. usable. Next.",
            ["It is 3.8, e.g. stable, i.e. usable.", "Next."],
        ),
        ("Use `x. y` here. Next.", ["Use `x. y` here.", "Next."]),
        (
            "Use this:\n```py\n# Done.\n- text!\n```\nNext.",
            ["Use this:\n```py\n# Done.\n- text!\n```", "Next."],
        ),
        (
            "Run this.\n```py\nprint('Hello!')\n```\nDone.",
            ["Run this.\n```py\nprint('Hello!')\n```", "Done."],
        ),
        (
            "Usa Python 3.8, p. ej. con `obj. método`. ¿Funciona?[1] Sí.",
            ["Usa Python 3.8, p. ej. con `obj. método`.", "¿Funciona?[1]", "Sí."],
        ),
        ("", []),
    ],
)
def test_split_sentences(text: str, expected: list[str]) -> None:
    assert split_sentences(text) == expected


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ('{"2": false, "1": true}', [True, False]),
        ('Verdicts:\n```json\n{"1": false, "2": true}\n```', [False, True]),
        ('{"1": true}', None),
        ('{"1": true, "2": 1}', None),
        ('{"1": true, "2": "false"}', None),
        ("No verdict", None),
    ],
)
def test_parse_verdicts(reply: str, expected: list[bool] | None) -> None:
    assert parse_verdicts(reply, 2) == expected


def test_summarize_pools_passages_and_sentences() -> None:
    first = AnswerRecord(
        "a", "en", True, False, "answered", "A. B.", (1, 2), 1, ("A.", "B."), (True, False)
    )
    gate = AnswerRecord("c", "es", True, False, "refused_by_gate", None, (), 0, (), None)
    summary = summarize(
        [
            first,
            replace(first, id="b", lang="es", cited_chunks=(3,), cited_relevant=0, verdicts=None),
            gate,
            replace(gate, id="d", outcome="refused_by_model"),
            replace(gate, id="e", answerable=False, hard_negative=True),
            replace(gate, id="f", answerable=False, outcome="refused_by_model"),
            AnswerRecord("g", "es", False, False, "answered", "C.", (), 0, ("C.",), (False,)),
        ]
    )
    assert summary == {
        "citation_precision": 0.333,
        "citation_recall": 0.5,
        "faithfulness": 0.333,
        "judged_sentences": 3,
        "unjudged_answers": 1,
        "uncited_answers": 0.333,
        "answerable": {"total": 4, "answered": 2, "refused_by_gate": 1, "refused_by_model": 1},
        "unanswerable": {
            "total": 3,
            "answered": 1,
            "refused_by_gate": 1,
            "refused_by_model": 1,
            "refused": 0.667,
            "refused_by_gate_alone": 0.333,
        },
        "by_lang": {
            "en": {"citation_precision": 0.5, "citation_recall": 1.0, "faithfulness": 0.5},
            "es": {"citation_precision": 0.0, "citation_recall": 0.0, "faithfulness": 0.0},
        },
    }


def test_empty_summary_has_undefined_rates() -> None:
    summary = summarize([])
    rates = {"citation_precision": None, "citation_recall": None, "faithfulness": None}
    assert {key: summary[key] for key in rates} == rates
    assert summary["by_lang"] == {"en": rates, "es": rates}
    assert summary["judged_sentences"] == summary["unjudged_answers"] == 0
    assert summary["uncited_answers"] is None
    assert summary["unanswerable"]["refused"] is None
    assert summary["unanswerable"]["refused_by_gate_alone"] is None
    uncited = AnswerRecord("a", "en", True, False, "answered", "A.", (), 0, ("A.",), (False,))
    assert summarize([uncited])["citation_precision"] is None
    assert summarize([uncited])["citation_recall"] == 0.0


def test_cached_llm_reuses_only_matching_calls(tmp_path: Path) -> None:
    model = Mock(name="model")
    model.name = "model-name"
    model.complete.side_effect = ["first", "second"]
    budget = Mock(spec=TokenBudget)
    folder = tmp_path / "cache"
    cache = CachedLLM(model, folder, budget)

    assert cache.name == model.name
    assert cache.complete("system", "user") == "first"
    assert CachedLLM(model, folder, budget).complete("system", "user") == "first"
    model.complete.assert_called_once_with("system", "user")
    budget.acquire.assert_called_once_with(estimate_tokens("systemuser") + OUTPUT_TOKENS)

    key = hashlib.sha256(b"model-name\0system\0user").hexdigest()
    assert json.loads((folder / f"{key}.json").read_text("utf-8")) == {
        "model": "model-name",
        "reply": "first",
    }
    assert cache.complete("different system", "user") == "second"
    assert model.complete.call_count == budget.acquire.call_count == 2


def test_evaluate_answers(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    questions = [
        Question("a", "en", "Cited?", "pep", "evidence", True),
        Question("b", "es", "¿Sin pasajes?", None, None, False, True),
        Question("c", "en", "Above threshold?", "pep", "evidence", True),
        Question("d", "en", "Model refused?", None, None, False),
        Question("e", "es", "¿Sin citas?", None, None, False),
    ]
    passages = [
        Candidate(Hit(10, 1, "pep", 0, "Uncited passage", 2, 0.8), 0.8, 0.8, None),
        Candidate(Hit(11, 1, "pep", 1, "Cited evidence", 2, 0.7), 0.7, 0.7, None),
    ]
    answer_question = Mock(
        side_effect=[
            Answer(True, "Supported.[2] Unsupported.", None, passages, [2]),
            Answer(False, None, AbstainReason.NO_PASSAGES),
            Answer(False, None, AbstainReason.INSUFFICIENT_EVIDENCE),
            Answer(False, None, AbstainReason.MODEL_DECLINED, passages),
            Answer(True, "Sin evidencia.", None, passages),
        ]
    )
    monkeypatch.setattr(answers, "answer_question", answer_question)
    db, embeddings, reranker = Mock(spec=Session), Mock(spec=EmbeddingProvider), Mock(spec=Reranker)
    llm, judge = Mock(), Mock()
    judge.complete.return_value = '{"1": true, "2": false}'
    options = AnswerOptions()

    result = answers.evaluate_answers(
        db,
        questions,
        {"a": {11}, "c": {11}},
        embeddings=embeddings,
        llm=llm,
        judge=judge,
        options=options,
        reranker=reranker,
    )

    records = result["records"]
    assert [record["outcome"] for record in records] == [
        "answered",
        "refused_by_gate",
        "refused_by_gate",
        "refused_by_model",
        "answered",
    ]
    assert records[0]["cited_chunks"] == (11,)
    assert records[0]["cited_relevant"] == 1
    assert records[0]["sentences"] == ("Supported.[2]", "Unsupported.")
    assert records[0]["verdicts"] == (True, False)
    assert records[1]["hard_negative"] is True
    assert records[2]["verdicts"] is None
    assert records[4]["verdicts"] == (False,)
    assert result["summary"]["faithfulness"] == 0.333
    judge.complete.assert_called_once_with(
        answers.JUDGE_PROMPT,
        "Cited passages:\n[2] Cited evidence\n\n"
        "Answer sentences:\n1. Supported.[2]\n\n2. Unsupported.",
    )
    assert [call.args[1] for call in answer_question.call_args_list] == [
        question.question for question in questions
    ]
    answer_question.assert_called_with(
        db, questions[-1].question, options, embeddings=embeddings, llm=llm, reranker=reranker
    )
    assert len(capsys.readouterr().out.splitlines()) == len(questions)
