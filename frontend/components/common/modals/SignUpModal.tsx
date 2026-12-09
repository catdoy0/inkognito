"use client";

import { TriangleAlert } from "lucide-react";

import CommonButton from "../widgets/CommonButton";
import CommonInput from "../widgets/CommonInput";
import Modal from "./Modal";

interface AreYouSureModalProps {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void | Promise<void>;
  header?: string;
  title?: string;
  description?: string;
  confirmLabel?: string;
  cancelLabel?: string;
}

export default function SignUpModal({
  open,
  onClose,
  onConfirm,
  title = "Are you sure?",
  description = "",
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
}: AreYouSureModalProps) {
  async function handleConfirm() {
    await onConfirm();
    onClose();
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      label={title}
      className="modal-open"
    >
      <div className="mb-5 flex flex-col items-start justify-between border-b-2 border-black/10 dark:border-white/10">
        <div className="mb-3 flex gap-2 flex-row">
        </div>
      </div>

        <CommonInput
          label="Email address"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          required
        />

      <div className="flex flex-col justify-end gap-2 border-t-2 border-black/10 pt-4 dark:border-white/10 sm:flex-row">
        <CommonButton type="button" variant="outline" onClick={onClose}>
          {cancelLabel}
        </CommonButton>
        <CommonButton type="button" onClick={() => void handleConfirm()}>
          {confirmLabel}
        </CommonButton>
      </div>
    </Modal>
  );
}
