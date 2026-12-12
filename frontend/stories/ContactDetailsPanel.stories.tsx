import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactDetailsPanel from "../components/landingpage/contact/ContactDetailsPanel";

const meta = {
  title: "Contact/Details Panel",
  component: ContactDetailsPanel,
  decorators: [(Story) => <div className="max-w-md p-4"><Story /></div>],
} satisfies Meta<typeof ContactDetailsPanel>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
