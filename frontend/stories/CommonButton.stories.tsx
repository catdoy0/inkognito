import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import CommonButton from "../components/common/widgets/CommonButton";

const meta = {
  title: "Common/CommonButton",
  component: CommonButton,
  args: {
    children: "Save changes",
    variant: "default",
  },
  argTypes: {
    children: { control: "text" },
    variant: {
      control: "select",
      options: ["default", "darkBlue", "outline", "none"],
    },
    disabled: { control: "boolean" }, },
} satisfies Meta<typeof CommonButton>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Outline: Story = {
  args: {
    children: "Cancel",
    variant: "outline",
  },
};


export const Unstyled: Story = {
  args: {
    children: "View details",
    variant: "none",
  },
};

export const Disabled: Story = {
  args: {
    children: "Unavailable",
    disabled: true,
  },
};
