import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { GoogleOAuthProvider } from "@react-oauth/google";
import { fn } from "storybook/test";

import GoogleSignInButton from "@/components/common/widgets/GoogleSignInButton";

const meta = {
  title: "Common/GoogleSignInButton",
  component: GoogleSignInButton,
  args: {
    onCredential: fn(),
    onError: fn(),
    isDark: false,
    intent: "signin",
  },
  decorators: [
    (Story) => (
      <GoogleOAuthProvider clientId="storybook-client-id.apps.googleusercontent.com">
        <Story />
      </GoogleOAuthProvider>
    ),
  ],
} satisfies Meta<typeof GoogleSignInButton>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
