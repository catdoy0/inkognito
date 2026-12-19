import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { fn } from "storybook/test";

import ContactMessageForm from "../app/landingpage/_components/contact/ContactMessageForm";

const meta = {
  title: "Contact/Message Form",
  component: ContactMessageForm,
  args: {
    selectedTopic: "",
    onSelectTopic: fn(),
  },
  decorators: [(Story) => <div className="max-w-xl p-4"><Story /></div>],
} satisfies Meta<typeof ContactMessageForm>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
