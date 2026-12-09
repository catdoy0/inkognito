import { useState, type ReactNode } from "react";

export interface ModalStoryState {
  open: boolean;
  onClose: () => void;
}

interface ModalStoryHarnessProps {
  children: (state: ModalStoryState) => ReactNode;
  onClose?: () => void;
}

export default function ModalStoryHarness({
  children,
  onClose,
}: ModalStoryHarnessProps) {
  const [open, setOpen] = useState(true);

  function closeModal() {
    onClose?.();
    setOpen(false);
  }

  return (
    <>
      <div className="flex min-h-64 items-center justify-center">
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="rounded-md bg-slate-800 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700"
        >
          Open modal
        </button>
      </div>
      {children({ open, onClose: closeModal })}
    </>
  );
}
