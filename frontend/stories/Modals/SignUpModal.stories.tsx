import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { fn } from "storybook/test";

import SignUpModal from "@/components/common/modals/SignUpModal";
import ModalStoryHarness from "./ModalStoryHarness";

const meta = {
  title: "Modals/SignUpModal",
  component: SignUpModal,
  args: {
    open: true,
    onClose: fn(),
    onConfirm: fn(),
  },
  argTypes: {
    open: { control: false },
    onClose: { control: false },
    onConfirm: { control: false },
  },
  render: (args) => (
    <ModalStoryHarness onClose={args.onClose}>
      {({ open, onClose }) => (
        <SignUpModal {...args} open={open} onClose={onClose} />
      )}
    </ModalStoryHarness>
  ),
} satisfies Meta<typeof SignUpModal>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

