import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import Logo1 from "../app/landingpage/_components/Logo1";

const meta = {
  title: "Logo/Logo1",
  component: Logo1,
  decorators: [
    (Story) => (
      <div className="inline-flex rounded-lg bg-[#003b39] p-6 text-white">
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Logo1>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
