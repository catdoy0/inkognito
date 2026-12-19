import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactPage from "../app/landingpage/_components/ContactPage";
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
        <div style={{ fontFamily: "Arial, Helvetica, sans-serif" }}>
          <Story />
        </div>
      </ThemeProvider>
    ),
  ],
} satisfies Meta<typeof ContactPage>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
