import { motion, useReducedMotion } from "framer-motion";

// Reveal هنگام ورود به viewport: Fade + حرکت عمودی کوتاه، یک‌بار.
// با prefers-reduced-motion: بدون حرکت (فقط نمایش).
export default function Reveal({ children, delay = 0, className = "" }) {
  const reduce = useReducedMotion();
  if (reduce) return <div className={className}>{children}</div>;
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.5, delay, ease: "easeOut" }}
    >
      {children}
    </motion.div>
  );
}
