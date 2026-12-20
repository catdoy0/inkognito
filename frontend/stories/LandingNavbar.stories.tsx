import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import LandingNavbar from "../app/landingpage/_components/LandingNavbar";
import { ThemeProvider } from "../context/ThemeContext";

const meta = {
  title: "Common/LandingNavbar",
  component: LandingNavbar,
  decorators: [(Story) => <ThemeProvider><Story /></ThemeProvider>],
} satisfies Meta<typeof LandingNavbar>;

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
