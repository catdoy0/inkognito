import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import SignupBanner from "../app/landingpage/_components/SignupBanner";

const meta = {
  title: "Landing/Signup Banner",
  component: SignupBanner,
} satisfies Meta<typeof SignupBanner>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
