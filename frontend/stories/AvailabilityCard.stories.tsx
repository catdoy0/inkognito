import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import AvailabilityCard from "../app/landingpage/_components/contact/AvailabilityCard";

const meta = {
  title: "Contact/Availability Card",
  component: AvailabilityCard,
  decorators: [(Story) => <div className="max-w-xl p-4"><Story /></div>],
} satisfies Meta<typeof AvailabilityCard>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
