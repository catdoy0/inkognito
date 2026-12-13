import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import MissionVisionSection from "../components/landingpage/about/MissionVisionSection";

const meta = {
  title: "About/Mission and Vision",
  component: MissionVisionSection,
} satisfies Meta<typeof MissionVisionSection>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
