import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import AboutCallToAction from "../app/landingpage/_components/about/AboutCallToAction";

const meta = {
  title: "About/Call to Action",
  component: AboutCallToAction,
} satisfies Meta<typeof AboutCallToAction>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
