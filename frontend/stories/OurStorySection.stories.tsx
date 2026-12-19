import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import OurStorySection from "../app/landingpage/_components/about/OurStorySection";

const meta = {
  title: "About/Our Story",
  component: OurStorySection,
} satisfies Meta<typeof OurStorySection>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
