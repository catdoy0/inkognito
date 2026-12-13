import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import LandingFooter from "../components/landingpage/LandingFooter";

const meta = {
  title: "Common/LandingFooter",
  component: LandingFooter,
} satisfies Meta<typeof LandingFooter>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
