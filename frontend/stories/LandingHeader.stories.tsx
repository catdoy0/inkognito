import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import LandingHeader from "../app/landingpage/_components/LandingHeader";
import { ThemeProvider } from "../context/ThemeContext";

const meta = {
  title: "Common/LandingHeader",
  component: LandingHeader,
  decorators: [(Story) => <ThemeProvider><Story /></ThemeProvider>],
} satisfies Meta<typeof LandingHeader>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Mobile: Story = {
  globals: {
    viewport: { value: "iphone13" },
  },
  parameters: {
    layout: "fullscreen",
  },
};
