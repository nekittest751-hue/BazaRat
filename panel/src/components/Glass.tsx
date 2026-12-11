import { motion } from "framer-motion";
import type { HTMLAttributes, ReactNode } from "react";

type Props = HTMLAttributes<HTMLDivElement> & { children: ReactNode; delay?: number };

export function Glass({ children, className = "", delay = 0, ...rest }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12, filter: "blur(6px)" }}
      animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
      transition={{ duration: 0.35, delay, ease: [0.22, 1, 0.36, 1] }}
      className={`glass ${className}`}
      {...(rest as object)}
    >
      {children}
    </motion.div>
  );
}

export function StatusDot({ status }: { status: string }) {
  const color =
    status === "online" ? "bg-emerald-400 shadow-[0_0_10px_#34d399]" : status === "dead" ? "bg-rose-500" : "bg-zinc-600";
  return <span className={`inline-block h-2 w-2 rounded-full ${color}`} />;
}
