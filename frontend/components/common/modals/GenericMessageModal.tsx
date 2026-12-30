"use client";
import { MessageSquare } from "lucide-react";

import CommonButton from "../widgets/CommonButton";
import Modal from "./Modal";

interface GenericMessageModalProps {
  open: boolean;
  onClose: () => void;
  header?: string;
  title?: string;
  description?: string;
  confirmLabel?: string;
}

export default function GenericMessageModal({
  open,
  onClose,
  header = "GenericMessageModal",
  title = "GenericMessageModal",
  description = "",
  confirmLabel = "Okay",
}: GenericMessageModalProps) {

  return (
    <Modal
      open={open}
      onClose={onClose}
      label={title}
      className="modal-open p-6"
    >
      <div className="mb-5 flex flex-col items-start justify-between border-b-2 border-black/10 dark:border-white/10">
        <div className="mb-3 flex gap-2 flex-row text-slate-400">
          <MessageSquare size={17}/>
          <p className="text-xs font-bold tracking-widest">
          {header}
          </p>
        </div>
      </div>

      <h1 className="mb-3 text-2xl font-bold text-gray-900 dark:text-gray-100">{title}</h1>
      <p className="mb-8 text-sm text-gray-600 dark:text-gray-400">{description}</p>

      <div className="flex flex-col justify-end gap-2 border-t-2 border-black/10 pt-4 dark:border-white/10 sm:flex-row">
        <CommonButton type="button" onClick={() => onClose()}>
          {confirmLabel}
        </CommonButton>
      </div>
    </Modal>
  );
}
