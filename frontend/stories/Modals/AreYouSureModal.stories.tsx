import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { fn } from "storybook/test";

import AreYouSureModal from "../../components/common/modals/AreYouSureModal";
import ModalStoryHarness from "./ModalStoryHarness";

const meta = {
  title: "Modals/AreYouSureModal",
  component: AreYouSureModal,
  args: {
    open: true,
    title: "Submit this request?",
    description: "You can review the details before submitting.",
    confirmLabel: "Submit",
    cancelLabel: "Cancel",
    variant: "default",
    onClose: fn(),
    onConfirm: fn(),
  },
  argTypes: {
    open: { control: false },
    onClose: { control: false },
    onConfirm: { control: false },
    variant: {
      control: "radio",
      options: ["default", "danger"],
    },
  },
  render: (args) => (
    <ModalStoryHarness onClose={args.onClose}>
      {({ open, onClose }) => (
        <AreYouSureModal {...args} open={open} onClose={onClose} />
      )}
    </ModalStoryHarness>
  ),
} satisfies Meta<typeof AreYouSureModal>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Danger: Story = {
  args: {
    title: "Delete this item?",
    description: "This action cannot be undone.",
    confirmLabel: "Delete",
    variant: "danger",
  },
};
