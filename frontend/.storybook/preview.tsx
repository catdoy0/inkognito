import type { Preview } from '@storybook/nextjs-vite'
import { useEffect, type ReactNode } from 'react'
import 'geist/css/sans.css'
import 'geist/css/mono.css'
import '../app/globals.css'

function PreviewTheme({ children, isDark }: { children: ReactNode; isDark: boolean }) {
  useEffect(() => {
    // Dialog portals render under document.body, outside the story wrapper.
    // Put the theme class on the document root so portaled content inherits it.
    document.documentElement.classList.toggle('dark', isDark)
  }, [isDark])

  return (
    <div className={isDark ? 'dark' : ''}>
      <div className="min-h-screen bg-background p-4 text-foreground">
        {children}
      </div>
    </div>
  )
}

const preview: Preview = {
  globalTypes: {
    theme: {
      name: "Theme",
      description: "Light or dark theme for the story",
      defaultValue: "light",
      toolbar: {
        icon: "mirror",
        items: [
          { value: "light", title: "Light" },
          { value: "dark", title: "Dark" },
        ],
        dynamicTitle: true,
      },
    },
  },
  decorators: [
    (Story, context) => {
      const isDark = context.globals.theme === "dark";

      return (
        <PreviewTheme isDark={isDark}>
          <Story />
        </PreviewTheme>
      );
    },
  ],
  parameters: {
    controls: {
      matchers: {
       color: /(background|color)$/i,
       date: /Date$/i,
      },
    },

    a11y: {
      // 'todo' - show a11y violations in the test UI only
      // 'error' - fail CI on a11y violations
      // 'off' - skip a11y checks entirely
      test: 'todo'
    }
  },
};

export default preview;
