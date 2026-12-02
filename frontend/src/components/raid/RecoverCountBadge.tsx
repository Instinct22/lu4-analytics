import { isRepeatRecovered } from "../../lib/raidTimers";

type Props = {
  count: number | undefined;
  className?: string;
};

/** Visible when a raid boss was returned to the queue two or more times. */
export default function RecoverCountBadge({ count = 0, className = "" }: Props) {
  if (!isRepeatRecovered(count)) return null;
  return (
    <span
      title={`Время респа неизвестно: босса возвращали в очередь ${count} раз`}
      className={[
        "inline-flex shrink-0 items-center rounded-md bg-fuchsia-500/20 px-1 py-px font-mono text-[0.65rem] font-bold tabular-nums text-fuchsia-200 ring-1 ring-fuchsia-400/50",
        className,
      ].join(" ")}
    >
      ×{count}
    </span>
  );
}
