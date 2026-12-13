import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';

import { I18nService } from '../../core/i18n/i18n.service';

/** Best similarity and the minimum score required to answer. */
@Component({
  selector: 'app-evidence-meter',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="summary" aria-hidden="true">
      <span class="match">
        <strong>{{ i18n.decimal(best()) }}</strong>
        {{ i18n.t().ask.bestMatch }}
      </span>
      <span class="minimum">
        {{ i18n.t().ask.minimumToAnswer }}
        <strong>{{ i18n.decimal(min()) }}</strong>
      </span>
    </div>
    <span class="track" role="img" [attr.aria-label]="description()">
      <span class="fill" [style.transform]="'scaleX(' + clamp(best()) + ')'"></span>
      <span class="tau" [style.left.%]="clamp(min()) * 100"></span>
    </span>
  `,
  styles: `
    :host {
      display: grid;
      gap: var(--space-3);
      padding: var(--space-4) 0 var(--space-2);
      border-top: 1px solid var(--line-soft);
    }
    .summary {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: var(--space-1) var(--space-4);
      color: var(--muted);
      font-size: 13px;
    }
    .summary strong {
      color: var(--text);
      font-family: var(--font-mono);
    }
    .match strong {
      margin-right: var(--space-1);
      font-size: 32px;
      line-height: 1;
    }
    .minimum strong {
      margin-left: var(--space-1);
    }
    .track {
      position: relative;
      height: var(--space-3);
      border-radius: var(--radius-pill);
      background: var(--track);
    }
    .fill {
      position: absolute;
      inset: 0;
      border-radius: var(--radius-pill);
      background: var(--accent);
      transform-origin: left;
      animation: grow 900ms var(--ease) both;
    }
    .tau {
      position: absolute;
      inset-block: calc(-1 * var(--space-1));
      width: 2px;
      transform: translateX(-50%);
      border-radius: var(--radius-pill);
      background: var(--text);
    }
    @keyframes grow {
      from {
        transform: scaleX(0);
      }
    }
  `,
})
export class EvidenceMeter {
  protected readonly i18n = inject(I18nService);

  readonly best = input.required<number>();
  readonly min = input.required<number>();

  protected readonly description = computed(() =>
    this.i18n.format(this.i18n.t().ask.evidenceLabel, {
      best: this.i18n.decimal(this.best()),
      min: this.i18n.decimal(this.min()),
    }),
  );

  protected clamp(value: number): number {
    return Math.min(1, Math.max(0, value));
  }
}
