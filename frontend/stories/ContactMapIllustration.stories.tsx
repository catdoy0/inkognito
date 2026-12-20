import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactMapIllustration from "../app/landingpage/_components/contact/ContactMapIllustration";

const meta = {
  title: "Contact/Map Illustration",
  component: ContactMapIllustration,
  decorators: [(Story) => <div className="max-w-2xl p-4"><Story /></div>],
} satisfies Meta<typeof ContactMapIllustration>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
