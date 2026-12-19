import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import DecorativeOrb from "../app/landingpage/_components/decorative/DecorativeOrb";

const meta = {
  title: "About/Decorative Orb",
  component: DecorativeOrb,
  args: {
    className: "size-40 bg-cyan-400/30",
  },
  argTypes: {
    className: { control: "text" },
  },
} satisfies Meta<typeof DecorativeOrb>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
