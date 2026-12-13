import { GoogleOAuthProvider } from "@react-oauth/google";
import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { fn } from "storybook/test";

import GoogleSignInButton2 from "@/components/common/widgets/GoogleSignInButton2";

const meta = {
  title: "Common/GoogleSignInButton/Custom design",
  component: GoogleSignInButton2,
  args: {
    onCredential: fn(),
    onError: fn(),
    label: "Sign up with Google",
  },
  decorators: [
    (Story) => (
      <GoogleOAuthProvider clientId="storybook-client-id.apps.googleusercontent.com">
        <div className="w-[360px]">
          <Story />
        </div>
      </GoogleOAuthProvider>
    ),
  ],
} satisfies Meta<typeof GoogleSignInButton2>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
