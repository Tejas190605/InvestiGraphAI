import React from "react";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  isLoading?: boolean;
  leftIcon?: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = "secondary",
  size = "md",
  isLoading = false,
  leftIcon,
  className = "",
  disabled,
  ...props
}) => {
  const baseStyle =
    "inline-flex items-center justify-center font-medium transition-all duration-150 focus-visible:outline-none disabled:opacity-50 disabled:cursor-not-allowed rounded-md border";

  const sizeStyles = {
    sm: "px-2.5 py-1 text-xs gap-1.5 h-7",
    md: "px-3.5 py-1.5 text-xs gap-2 h-9",
    lg: "px-4 py-2 text-sm gap-2 h-10",
  };

  const variantStyles = {
    primary:
      "bg-[#3dd3b2] text-[#07090e] border-[#3dd3b2] hover:bg-[#32b89b] font-semibold shadow-sm",
    secondary:
      "bg-[#131922] text-slate-200 border-white/10 hover:bg-[#1a2230] hover:text-white hover:border-white/20",
    outline:
      "bg-transparent text-slate-300 border-white/15 hover:border-white/30 hover:text-white",
    ghost:
      "bg-transparent text-slate-400 border-transparent hover:bg-white/5 hover:text-slate-200",
    danger:
      "bg-rose-500/10 text-rose-400 border-rose-500/30 hover:bg-rose-500/20 hover:text-rose-300",
  };

  return (
    <button
      className={`${baseStyle} ${sizeStyles[size]} ${variantStyles[variant]} ${className}`}
      disabled={disabled || isLoading}
      {...props}
    >
      {isLoading ? (
        <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" />
      ) : (
        leftIcon
      )}
      <span>{children}</span>
    </button>
  );
};
