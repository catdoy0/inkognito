import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { Upload } from "lucide-react";

import LandingFeatureCard from "../app/landingpage/_components/LandingFeatureCard";

const meta = {
  title: "Landing/LandingFeatureCard",
  component: LandingFeatureCard,
  args: {
    icon: Upload,
    title: "Cloud & Mobile Upload",
    description:
      "Upload documents from your phone or cloud storage before you arrive.",
  },
  argTypes: {
    icon: { control: false },
    title: { control: "text" },
    description: { control: "text" },
  },
  decorators: [
    (Story) => (
      <div className="max-w-sm bg-[#e7fbf8] p-12 dark:bg-[#003b39]">
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof LandingFeatureCard>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
