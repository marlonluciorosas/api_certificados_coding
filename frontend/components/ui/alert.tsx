import type { HTMLAttributes, ReactNode } from "react";

type AlertVariant = "default" | "warning" | "destructive";

type AlertProps = HTMLAttributes<HTMLDivElement> & {
  variant?: AlertVariant;
  children: ReactNode;
};

const variantClasses: Record<AlertVariant, string> = {
  default: "border-slate-200 bg-white text-slate-800",
  warning: "border-amber-200 bg-amber-50 text-amber-950",
  destructive: "border-red-200 bg-red-50 text-red-800",
};

export function Alert({ variant = "default", className = "", children, ...props }: AlertProps) {
  return (
    <div className={`relative w-full rounded-xl border p-4 ${variantClasses[variant]} ${className}`} role="alert" {...props}>
      {children}
    </div>
  );
}

export function AlertTitle({ className = "", children, ...props }: HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={`mb-1 font-bold leading-none tracking-tight ${className}`} {...props}>{children}</h3>;
}

export function AlertDescription({ className = "", children, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`text-sm leading-6 ${className}`} {...props}>{children}</div>;
}
