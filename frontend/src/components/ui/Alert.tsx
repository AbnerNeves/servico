import React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info } from "lucide-react";

type AlertVariant = "info" | "success" | "warning" | "error";

const ALERT_STYLES: Record<AlertVariant, { cls: string; icon: React.ReactNode }> = {
  info: {
    cls: "border-info/30 bg-info-soft text-info",
    icon: <Info className="h-4 w-4 shrink-0" aria-hidden="true" />,
  },
  success: {
    cls: "border-primary/30 bg-primary-soft text-primary-dark",
    icon: <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />,
  },
  warning: {
    cls: "border-amber-400 bg-accent-soft text-neutral-dark",
    icon: <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />,
  },
  error: {
    cls: "border-danger/40 bg-danger-soft text-danger",
    icon: <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />,
  },
};

export function Alert({
  variant = "info",
  title,
  children,
  className = "",
}: {
  variant?: AlertVariant;
  title?: string;
  children: React.ReactNode;
  className?: string;
}) {
  const cfg = ALERT_STYLES[variant];
  return (
    <div
      role={variant === "error" ? "alert" : "status"}
      className={`flex items-start gap-2.5 rounded-lg border px-4 py-3 text-sm ${cfg.cls} ${className}`}
    >
      <div className="mt-0.5">{cfg.icon}</div>
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        <div>{children}</div>
      </div>
    </div>
  );
}
