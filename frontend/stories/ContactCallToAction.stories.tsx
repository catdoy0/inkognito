import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactCallToAction from "../app/landingpage/_components/contact/ContactCallToAction";

const meta = {
  title: "Contact/Call to Action",
  component: ContactCallToAction,
} satisfies Meta<typeof ContactCallToAction>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
