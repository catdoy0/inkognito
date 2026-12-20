import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactBackdrop from "../app/landingpage/_components/contact/ContactBackdrop";

const meta = {
  title: "Contact/Background Shapes",
  component: ContactBackdrop,
  decorators: [(Story) => <div className="relative h-72 overflow-hidden bg-[#078f8e]"><Story /></div>],
} satisfies Meta<typeof ContactBackdrop>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
