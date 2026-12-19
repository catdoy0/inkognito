import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { GoogleOAuthProvider } from "@react-oauth/google";
import { useState, type ReactNode } from "react";
import { Provider } from "react-redux";
import { fn } from "storybook/test";

import AuthModal, { type AuthModalMode } from "@/components/common/modals/authModal/AuthModal";
import SignIn from "@/components/common/modals/authModal/SignIn";
import SignUp from "@/components/common/modals/authModal/SignUp";
import { ThemeProvider } from "@/context/ThemeContext";
import { makeStore } from "@/reduxStore/store";
import ModalStoryHarness from "./ModalStoryHarness";

interface AuthModalStoryProps {
  initialMode: AuthModalMode;
  onClose: () => void;
  onAuthenticated: () => void;
  onSubmitOverride: () => void | Promise<void>;
  onGoogleCredential: (credential: string) => void | Promise<void>;
  onGoogleError: (message: string) => void;
}

function AuthStoryProviders({ children }: { children: ReactNode }) {
  const [store] = useState(makeStore);

  return (
    <Provider store={store}>
      <ThemeProvider>{children}</ThemeProvider>
    </Provider>
  );
}

function AuthModalStory({
  initialMode,
  onClose,
  onAuthenticated,
  onSubmitOverride,
  onGoogleCredential,
  onGoogleError,
}: AuthModalStoryProps) {
  const [mode, setMode] = useState(initialMode);

  return (
    <ModalStoryHarness onClose={onClose}>
      {({ open, onClose: closeModal }) => (
        <AuthModal
          open={open}
          onClose={closeModal}
          mode={mode}
          onModeChange={setMode}
        >
          {mode === "signup" ? (
            <SignUp
              onAuthenticated={onAuthenticated}
              onSubmitOverride={onSubmitOverride}
              onGoogleCredential={onGoogleCredential}
              onGoogleError={onGoogleError}
            />
          ) : (
            <SignIn
              onAuthenticated={onAuthenticated}
              onSubmitOverride={onSubmitOverride}
              onGoogleCredential={onGoogleCredential}
              onGoogleError={onGoogleError}
            />
          )}
        </AuthModal>
      )}
    </ModalStoryHarness>
  );
}

const meta = {
  title: "Modals/AuthModal",
  component: AuthModalStory,
  args: {
    initialMode: "signup",
    onClose: fn(),
    onAuthenticated: fn(),
    onSubmitOverride: fn(),
    onGoogleCredential: fn(),
    onGoogleError: fn(),
  },
  argTypes: {
    initialMode: { control: "radio", options: ["signin", "signup"] },
    onClose: { control: false },
    onAuthenticated: { control: false },
    onSubmitOverride: { control: false },
    onGoogleCredential: { control: false },
    onGoogleError: { control: false },
  },
  decorators: [
    (Story) => (
      <GoogleOAuthProvider clientId="storybook-client-id.apps.googleusercontent.com">
        <AuthStoryProviders>
          <Story />
        </AuthStoryProviders>
      </GoogleOAuthProvider>
    ),
  ],
} satisfies Meta<typeof AuthModalStory>;

export default meta;
type Story = StoryObj<typeof meta>;

export const SignUpStory: Story = {};

export const SignInStory: Story = {
  args: {
    initialMode: "signin",
  },
};
