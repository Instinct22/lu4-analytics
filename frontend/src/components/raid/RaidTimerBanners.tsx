import { useMemo, useState, type MouseEvent, type ReactNode } from "react";
import { ConfirmDialog } from "../ui";
import type { RaidBoss } from "../../lib/raidBosses";
import type { TimerSnapshot } from "../../lib/raidTimers";

type Entry = { boss: RaidBoss; timer: TimerSnapshot };

type PendingAction =
  | { type: "one"; bossId: number; bossName: string }
  | { type: "all"; count: number }
  | { type: "recover"; count: number };

type Props = {
  active: Entry[];
  waiting: Entry[];
  overdue: Entry[];
  notesByBossId: Map<number, string>;
  onSelect: (id: number) => void;
  canClear?: boolean;
  onClear?: (bossId: number) => void;
  onRecover?: () => void;
  recovering?: boolean;
};

function BossChipLabel({ name, note }: { name: string; note?: string }) {
  const label = note ? `${name} (${note})` : name;
  return (
    <span className="max-w-[12rem] truncate text-xs text-zinc-200" title={label}>
      {name}
      {note ? <span className="text-zinc-400"> ({note})</span> : null}
    </span>
  );
}

function Chip({
  entry,
  note,
  onSelect,
}: {
  entry: Entry;
  note?: string;
  onSelect: (id: number) => void;
}) {
  const recovered = entry.timer.recovered;
  return (
    <button
      type="button"
      onClick={() => onSelect(entry.boss.id)}
      title={recovered ? "Окно этого цикла удвоено после просрочки" : undefined}
      className={[
        "inline-flex items-center gap-2 rounded-xl px-2.5 py-1.5 text-left ring-1 transition",
        recovered
          ? "bg-red-500/20 ring-red-400/40 hover:ring-red-300/60"
          : "bg-zinc-950/50 ring-zinc-700/70 hover:ring-amber-500/40",
      ].join(" ")}
    >
      <BossChipLabel name={entry.boss.name} note={note} />
      <span className={`font-mono text-xs font-semibold tabular-nums ${entry.timer.colorClass}`}>
        {entry.timer.display}
      </span>
    </button>
  );
}

function OverdueChip({
  entry,
  note,
  onSelect,
  onRequestClear,
  canClear,
}: {
  entry: Entry;
  note?: string;
  onSelect: (id: number) => void;
  onRequestClear: (entry: Entry) => void;
  canClear: boolean;
}) {
  const handleClear = (e: MouseEvent) => {
    e.stopPropagation();
    onRequestClear(entry);
  };

  return (
    <div className="inline-flex items-stretch overflow-hidden rounded-xl bg-zinc-950/50 ring-1 ring-red-900/50">
      <button
        type="button"
        onClick={() => onSelect(entry.boss.id)}
        className="inline-flex items-center gap-2 px-2.5 py-1.5 text-left transition hover:bg-red-950/30"
      >
        <BossChipLabel name={entry.boss.name} note={note} />
        <span className={`font-mono text-xs font-semibold tabular-nums ${entry.timer.colorClass}`}>
          {entry.timer.display}
        </span>
      </button>
      {canClear && (
        <button
          type="button"
          onClick={handleClear}
          aria-label={`Сбросить таймер ${entry.boss.name}`}
          className="flex w-8 shrink-0 items-center justify-center border-l border-red-900/40 text-sm text-red-400 transition hover:bg-red-900/40 hover:text-red-200"
        >
          ×
        </button>
      )}
    </div>
  );
}

function CollapsibleTimerSection({
  title,
  titleClassName,
  containerClassName,
  count,
  open,
  onToggle,
  borderClassName,
  headerExtra,
  children,
}: {
  title: string;
  titleClassName: string;
  containerClassName: string;
  count: number;
  open: boolean;
  onToggle: () => void;
  borderClassName: string;
  headerExtra?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className={`rounded-2xl border shadow-panel ${containerClassName}`}>
      <div className="flex items-center gap-2 px-4 py-3">
        <button
          type="button"
          onClick={onToggle}
          aria-expanded={open}
          aria-label={open ? "Свернуть" : "Развернуть"}
          className="flex min-w-0 flex-1 items-center gap-3 rounded-lg text-left transition hover:opacity-90"
        >
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-zinc-700/80 bg-zinc-900/60 text-sm font-semibold text-zinc-300">
            {open ? "−" : "+"}
          </span>
          <div className="flex min-w-0 flex-1 items-center gap-2">
            <p className={`text-[0.7rem] font-medium uppercase tracking-wider ${titleClassName}`}>
              {title}
            </p>
            <span className="shrink-0 text-xs tabular-nums text-zinc-500">{count}</span>
          </div>
        </button>
        {headerExtra}
      </div>
      {open && (
        <div className={`flex flex-wrap gap-2 border-t px-4 py-3 ${borderClassName}`}>{children}</div>
      )}
    </div>
  );
}

export default function RaidTimerBanners({
  active,
  waiting,
  overdue,
  notesByBossId,
  onSelect,
  canClear = false,
  onClear,
  onRecover,
  recovering = false,
}: Props) {
  const [waitingOpen, setWaitingOpen] = useState(false);
  const [redOpen, setRedOpen] = useState(false);
  const [pending, setPending] = useState<PendingAction | null>(null);

  const sortedActive = useMemo(
    () =>
      [...active].sort((a, b) => {
        const order = { soon: 0, window: 1, waiting: 2, overdue: 3, idle: 4 } as const;
        const d = order[a.timer.phase] - order[b.timer.phase];
        if (d !== 0) return d;
        if (a.timer.phase === "window") {
          return a.timer.remainingToMaxMs - b.timer.remainingToMaxMs;
        }
        return a.timer.remainingToMinMs - b.timer.remainingToMinMs;
      }),
    [active],
  );

  const sortedWaiting = useMemo(
    () => [...waiting].sort((a, b) => a.timer.remainingToMinMs - b.timer.remainingToMinMs),
    [waiting],
  );

  const sortedOverdue = useMemo(
    () => [...overdue].sort((a, b) => b.timer.remainingToMaxMs - a.timer.remainingToMaxMs),
    [overdue],
  );

  const clearOverdue = onClear ?? (() => {});

  const confirmDialog = useMemo(() => {
    if (!pending) return null;
    if (pending.type === "recover") {
      return {
        title: "Вернуть в очередь",
        message:
          pending.count === 1
            ? "Вернуть просроченный таймер в очередь? Если до окна больше 30 минут, босс попадёт в «Активные таймеры», иначе в «Скоро / окно респа». Окно этого цикла станет вдвое шире."
            : `Вернуть ${pending.count} просроченных таймеров в очередь? Если до окна больше 30 минут, босс попадёт в «Активные таймеры», иначе в «Скоро / окно респа». Окно этого цикла станет вдвое шире.`,
        confirmLabel: "Вернуть",
        tone: "default" as const,
      };
    }
    if (pending.type === "one") {
      return {
        title: "Сброс таймера",
        message: `Сбросить таймер «${pending.bossName}»?`,
        confirmLabel: "Сбросить",
        tone: "danger" as const,
      };
    }
    return {
      title: "Сброс таймеров",
      message:
        pending.count === 1
          ? "Сбросить просроченный таймер?"
          : `Сбросить все ${pending.count} просроченных таймеров?`,
      confirmLabel: "Сбросить все",
      tone: "danger" as const,
    };
  }, [pending]);

  const handleConfirm = () => {
    if (!pending) return;
    if (pending.type === "recover") {
      onRecover?.();
    } else if (pending.type === "one") {
      clearOverdue(pending.bossId);
    } else {
      for (const entry of sortedOverdue) {
        clearOverdue(entry.boss.id);
      }
    }
    setPending(null);
  };

  if (sortedActive.length === 0 && sortedWaiting.length === 0 && sortedOverdue.length === 0) {
    return null;
  }

  return (
    <>
      <div className="mb-5 space-y-2">
        {sortedActive.length > 0 && (
          <div className="rounded-2xl border border-amber-500/25 bg-amber-500/5 shadow-panel">
            <div className="flex items-center px-4 py-3">
              <p className="text-[0.7rem] font-medium uppercase tracking-wider text-amber-400/90">
                Скоро / окно респа
              </p>
              <span className="ml-2 shrink-0 text-xs tabular-nums text-zinc-500">
                {sortedActive.length}
              </span>
            </div>
            <div className="flex flex-wrap gap-2 border-t border-amber-500/15 px-4 py-3">
              {sortedActive.map((e) => (
                <Chip
                  key={e.boss.id}
                  entry={e}
                  note={notesByBossId.get(e.boss.id)}
                  onSelect={onSelect}
                />
              ))}
            </div>
          </div>
        )}

        {sortedWaiting.length > 0 && (
          <CollapsibleTimerSection
            title="Активные таймеры"
            titleClassName="text-zinc-300"
            containerClassName="border-zinc-700/60 bg-zinc-900/40"
            count={sortedWaiting.length}
            open={waitingOpen}
            onToggle={() => setWaitingOpen((v) => !v)}
            borderClassName="border-zinc-800/80"
          >
            {sortedWaiting.map((e) => (
              <Chip
                key={e.boss.id}
                entry={e}
                note={notesByBossId.get(e.boss.id)}
                onSelect={onSelect}
              />
            ))}
          </CollapsibleTimerSection>
        )}

        {sortedOverdue.length > 0 && (
          <CollapsibleTimerSection
            title="Просроченные таймеры"
            titleClassName="text-red-400/90"
            containerClassName="border-red-900/40 bg-red-950/20"
            count={sortedOverdue.length}
            open={redOpen}
            onToggle={() => setRedOpen((v) => !v)}
            borderClassName="border-red-900/30"
            headerExtra={
              canClear ? (
                <div className="flex shrink-0 items-center gap-2">
                  {onRecover && (
                    <button
                      type="button"
                      disabled={recovering}
                      onClick={() => setPending({ type: "recover", count: sortedOverdue.length })}
                      className="shrink-0 rounded-lg border border-amber-700/50 bg-amber-950/40 px-2.5 py-1 text-[0.65rem] font-semibold uppercase tracking-wide text-amber-200 transition hover:border-amber-500/60 hover:bg-amber-900/40 hover:text-amber-50 disabled:opacity-50"
                    >
                      Вернуть в очередь
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => setPending({ type: "all", count: sortedOverdue.length })}
                    className="shrink-0 rounded-lg border border-red-800/60 bg-red-950/40 px-2.5 py-1 text-[0.65rem] font-semibold uppercase tracking-wide text-red-300 transition hover:border-red-600/60 hover:bg-red-900/50 hover:text-red-100"
                  >
                    Сбросить все
                  </button>
                </div>
              ) : null
            }
          >
            {sortedOverdue.map((e) => (
              <OverdueChip
                key={e.boss.id}
                entry={e}
                note={notesByBossId.get(e.boss.id)}
                onSelect={onSelect}
                onRequestClear={(entry) =>
                  setPending({
                    type: "one",
                    bossId: entry.boss.id,
                    bossName: entry.boss.name,
                  })
                }
                canClear={canClear}
              />
            ))}
          </CollapsibleTimerSection>
        )}
      </div>

      <ConfirmDialog
        open={pending != null}
        title={confirmDialog?.title ?? ""}
        message={confirmDialog?.message ?? ""}
        confirmLabel={confirmDialog?.confirmLabel}
        tone={confirmDialog?.tone ?? "danger"}
        onConfirm={handleConfirm}
        onCancel={() => setPending(null)}
      />
    </>
  );
}
