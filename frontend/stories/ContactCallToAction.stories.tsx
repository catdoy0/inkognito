import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactCallToAction from "../components/landingpage/contact/ContactCallToAction";

const meta = {
  title: "Contact/Call to Action",
  component: ContactCallToAction,
} satisfies Meta<typeof ContactCallToAction>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
