"use client";

import React from "react";

type ButtonVariant = "primary" | "secondary" | "danger" | "accent" | "ghost";
type ButtonSize = "sm" | "md" | "lg";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-primary text-white hover:bg-primary-dark focus-visible:ring-2 focus-visible:ring-primary-dark disabled:bg-primary/50",
  secondary:
    "bg-white text-neutral-dark border border-surface-border hover:bg-slate-50 disabled:opacity-50",
  danger:
    "bg-danger text-white hover:bg-red-700 focus-visible:ring-2 focus-visible:ring-danger disabled:opacity-50",
  accent:
    "bg-accent text-neutral-dark hover:bg-amber-400 focus-visible:ring-2 focus-visible:ring-amber-500 disabled:opacity-50",
  ghost: "bg-transparent text-neutral-dark hover:bg-slate-100 disabled:opacity-50",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "px-3 py-1.5 text-xs",
  md: "px-4 py-2 text-sm",
  lg: "px-5 py-2.5 text-base",
};

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  className = "",
  children,
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors cursor-pointer disabled:cursor-not-allowed ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
      {...rest}
    >
      {loading && (
        <span
          className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent"
          aria-hidden="true"
        />
      )}
      {children}
    </button>
  );
}
