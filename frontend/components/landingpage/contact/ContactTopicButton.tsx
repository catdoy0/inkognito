import type { LucideIcon } from "lucide-react";

interface ContactTopicButtonProps {
  icon: LucideIcon;
  label: string;
  selected?: boolean;
  onClick?: () => void;
}

export default function ContactTopicButton({ icon: Icon, label, selected = false, onClick }: ContactTopicButtonProps) {
  return (
    <button
      type="button"
      aria-pressed={selected}
      onClick={onClick}
      className={`flex min-h-12 w-full items-center gap-2 rounded-xl border px-3 py-2 text-left text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-600 ${selected ? "border-teal-600 bg-[#dff8f2] text-[#035e5b]" : "border-teal-100 bg-[#f7fcfb] hover:border-teal-300 hover:bg-[#eefaf7]"}`}
    >
      <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-[#dff8f2] text-[#078f8e]"><Icon aria-hidden="true" className="size-4" /></span>
      {label}
    </button>
  );
}
