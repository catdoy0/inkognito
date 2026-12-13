import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { fn } from "storybook/test";

import SecretModal from "@/components/common/modals/SecretModal";
import ModalStoryHarness from "./ModalStoryHarness";

const meta = {
  title: "Modals/SecretModal",
  component: SecretModal,
  args: {
    open: true,
    onClose: fn(),
  },
  argTypes: {
    open: { control: false },
    onClose: { control: false },
  },
  render: (args) => (
    <ModalStoryHarness onClose={args.onClose}>
      {({ open, onClose }) => (
        <SecretModal open={open} onClose={onClose} />
      )}
    </ModalStoryHarness>
  ),
} satisfies Meta<typeof SecretModal>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

