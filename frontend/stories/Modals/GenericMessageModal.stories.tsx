import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { fn } from "storybook/test";

import GenericMessageModal from "@/components/common/modals/GenericMessageModal";
import ModalStoryHarness from "./ModalStoryHarness";

const meta = {
  title: "Modals/GenericMessageModal",
  component: GenericMessageModal,
  args: {
    open: true,
    title: "Generic Message Title",
    header: "200",
    description: "generic message description",
    confirmLabel: "Okay",
    onClose: fn(),
  },
  argTypes: {
    open: { control: false },
    onClose: { control: false },
  },
  render: (args) => (
    <ModalStoryHarness onClose={args.onClose}>
      {({ open, onClose }) => (
        <GenericMessageModal {...args} open={open} onClose={onClose} />
      )}
    </ModalStoryHarness>
  ),
} satisfies Meta<typeof GenericMessageModal>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  args: {
    header: "200\n"
  }
};
