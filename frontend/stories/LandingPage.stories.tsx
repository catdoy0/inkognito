import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import LandingPage from "../app/landingpage/_components/LandingPage";
import LandingLayout from "../app/landingpage/layout";
import { ThemeProvider } from "../context/ThemeContext";

const meta = {
  title: "Pages/LandingPage",
  component: LandingPage,
  parameters: {
    layout: "fullscreen",
  },
  decorators: [
    (Story) => (
      <ThemeProvider>
        <LandingLayout params={Promise.resolve({})}>
          <div style={{ fontFamily: "Arial, Helvetica, sans-serif" }}>
            <Story />
          </div>
        </LandingLayout>
      </ThemeProvider>
    ),
  ],
} satisfies Meta<typeof LandingPage>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
