import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { FileText } from "lucide-react";
import { fn } from "storybook/test";

import ContactTopicButton from "../app/landingpage/_components/contact/ContactTopicButton";

const meta = {
  title: "Contact/Buttons/Topic Button",
  component: ContactTopicButton,
  args: {
    icon: FileText,
    label: "Order support",
    selected: false,
    onClick: fn(),
  },
  argTypes: {
    icon: { control: false },
  },
} satisfies Meta<typeof ContactTopicButton>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Selected: Story = {
  args: { selected: true },
};
