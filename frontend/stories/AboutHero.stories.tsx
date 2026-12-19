import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import AboutHero from "../app/landingpage/_components/about/AboutHero";

const meta = {
  title: "About/Hero",
  component: AboutHero,
} satisfies Meta<typeof AboutHero>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
