import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import AboutDifferencesSection from "../components/landingpage/about/AboutDifferencesSection";

const meta = {
  title: "About/What Makes Us Different",
  component: AboutDifferencesSection,
} satisfies Meta<typeof AboutDifferencesSection>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
