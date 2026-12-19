import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import DecorativeBand from "../app/landingpage/_components/decorative/DecorativeBand";

const meta = {
  title: "About/Decorative Band",
  component: DecorativeBand,
  args: {
    className: "h-24 w-64 rotate-[-12deg] bg-teal-400/30",
  },
  argTypes: {
    className: { control: "text" },
  },
} satisfies Meta<typeof DecorativeBand>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
