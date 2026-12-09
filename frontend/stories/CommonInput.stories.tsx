import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { Mail } from "lucide-react";
import { fn } from "storybook/test";

import CommonInput from "../components/common/widgets/CommonInput";

const meta = {
  title: "Common/CommonInput",
  component: CommonInput,
  args: {
    id: "email",
    label: "Email address",
    placeholder: "you@example.com",
    type: "email",
    onChange: fn(),
  },
  argTypes: {
    type: {
      control: "select",
      options: ["text", "email", "password", "search"],
    },
    icon: { control: false },
    error: { control: "text" },
    required: { control: "boolean" },
    disabled: { control: "boolean" },
  },
  render: (args) => (
    <div className="w-full max-w-md">
      <CommonInput {...args} />
    </div>
  ),
} satisfies Meta<typeof CommonInput>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Required: Story = {
  args: {
    required: true,
  },
};

export const WithIcon: Story = {
  args: {
    icon: <Mail className="size-4" />,
  },
};

export const Error: Story = {
  args: {
    error: "Please enter a valid email address.",
  },
};

export const Password: Story = {
  args: {
    id: "password",
    label: "Password",
    placeholder: "Enter your password",
    type: "password",
  },
};
