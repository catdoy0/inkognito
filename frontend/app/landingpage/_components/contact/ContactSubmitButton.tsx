interface ContactSubmitButtonProps {
  children?: string;
}

export default function ContactSubmitButton({ children = "SEND MESSAGE" }: ContactSubmitButtonProps) {
  return (
    <button
      type="submit"
      className="rounded-lg bg-[#003b39] px-5 py-2.5 text-xs font-bold text-white transition hover:bg-[#075955] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-600"
    >
      {children}
    </button>
  );
}
