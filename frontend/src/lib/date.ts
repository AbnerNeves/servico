const DEFAULT_TZ = process.env.NEXT_PUBLIC_TZ_EXIBICAO || "America/Manaus";

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("pt-BR", {
      timeZone: DEFAULT_TZ,
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("pt-BR", {
      timeZone: DEFAULT_TZ,
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function formatTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("pt-BR", {
      timeZone: DEFAULT_TZ,
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

/** Stable YYYY-MM-DD key in the configured display timezone for grouping by day. */
export function formatDayGroupKey(iso: string): string {
  try {
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone: DEFAULT_TZ,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).formatToParts(new Date(iso));
    const y = parts.find((p) => p.type === "year")?.value ?? "0000";
    const m = parts.find((p) => p.type === "month")?.value ?? "00";
    const d = parts.find((p) => p.type === "day")?.value ?? "00";
    return `${y}-${m}-${d}`;
  } catch {
    return iso.slice(0, 10);
  }
}

/** Human-friendly pt-BR day heading (ex.: "Sexta-feira, 04/12/2026"). */
export function formatDayGroupLabel(iso: string): string {
  try {
    const formatted = new Intl.DateTimeFormat("pt-BR", {
      timeZone: DEFAULT_TZ,
      weekday: "long",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));
    return formatted.charAt(0).toUpperCase() + formatted.slice(1);
  } catch {
    return formatDate(iso);
  }
}

/** Formats a Date for `<input type="datetime-local" />` in local browser time. */
export function toDateTimeLocalValue(date: Date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours()
  )}:${pad(date.getMinutes())}`;
}

/** Converts `<input type="datetime-local" />` string to UTC ISO string. */
export function fromDateTimeLocalToIso(value: string): string {
  return new Date(value).toISOString();
}
