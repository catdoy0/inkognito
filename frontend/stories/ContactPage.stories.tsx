import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactPage from "../app/landingpage/_components/ContactPage";
import LandingLayout from "../app/landingpage/layout";
import { ThemeProvider } from "../context/ThemeContext";

const meta = {
  title: "Pages/ContactPage",
  component: ContactPage,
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
} satisfies Meta<typeof ContactPage>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
