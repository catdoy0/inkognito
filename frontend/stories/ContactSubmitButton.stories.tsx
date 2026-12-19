import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactSubmitButton from "../app/landingpage/_components/contact/ContactSubmitButton";

const meta = {
  title: "Contact/Buttons/Submit Button",
  component: ContactSubmitButton,
  args: {
    children: "SEND MESSAGE",
  },
  argTypes: {
    children: { control: "text" },
  },
} satisfies Meta<typeof ContactSubmitButton>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
