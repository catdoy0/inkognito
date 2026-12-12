import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { fn } from "storybook/test";

import SupportOptions from "../components/landingpage/contact/SupportOptions";

const meta = {
  title: "Contact/Support Options",
  component: SupportOptions,
  args: {
    selectedTopic: "",
    onSelectTopic: fn(),
  },
  decorators: [(Story) => <div className="max-w-xl p-4"><Story /></div>],
} satisfies Meta<typeof SupportOptions>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
