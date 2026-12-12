import type { LucideIcon } from "lucide-react";

interface LandingFeatureCardProps {
  icon: LucideIcon;
  title: string;
  description: string;
}

export default function LandingFeatureCard({
  icon: Icon,
  title,
  description,
}: LandingFeatureCardProps) {
  return (
    <article className="relative flex min-h-64 flex-col items-center rounded-2xl bg-white px-6 pb-7 pt-16 text-center shadow-lg shadow-teal-950/10 transition-transform hover:-translate-y-1 dark:bg-[#006965] dark:text-white">
      <div className="absolute -top-10 grid size-20 place-items-center rounded-full border-4 border-[#00d6d1] bg-[#c4fffb] text-[#003c3b] shadow-md">
        <Icon aria-hidden="true" className="size-10" strokeWidth={2.5} />
      </div>
      <h3 className="text-lg font-bold text-[#073f3e] dark:text-white">
        {title}
      </h3>
      <p className="mt-4 max-w-xs text-sm leading-5 text-slate-600 dark:text-teal-50/90">
        {description}
      </p>
    </article>
  );
}
