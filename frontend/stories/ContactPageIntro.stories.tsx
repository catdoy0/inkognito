import type { Meta, StoryObj } from "@storybook/nextjs-vite";

import ContactPageIntro from "../app/landingpage/_components/contact/ContactPageIntro";

const meta = {
  title: "Contact/Page Intro",
  component: ContactPageIntro,
  decorators: [(Story) => <div className="bg-[#078f8e] p-8"><Story /></div>],
} satisfies Meta<typeof ContactPageIntro>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
