import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import AboutPage from "../app/landingpage/_components/AboutPage";
import { ThemeProvider } from "../context/ThemeContext";

const meta = {
  title: "Pages/AboutPage",
  component: AboutPage,
  parameters: {
    layout: "fullscreen",
  },
  decorators: [
    (Story) => (
      <ThemeProvider>
        <div style={{ fontFamily: "Arial, Helvetica, sans-serif" }}>
          <Story />
        </div>
      </ThemeProvider>
    ),
  ],
} satisfies Meta<typeof AboutPage>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
