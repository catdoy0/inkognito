"use client";

import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";

import { useTheme } from "@/context/ThemeContext";

interface DarkModeButtonProps {
  className?: string;
}

export default function DarkModeButton({ className = "" }: DarkModeButtonProps) {
  const { isDark, toggleTheme } = useTheme();
  const [hasMounted, setHasMounted] = useState(false);

  useEffect(() => {
    setHasMounted(true);
  }, []);

  // Keep the server and first client render identical. The provider can
  // restore the saved theme before this button hydrates.
  const visibleIsDark = hasMounted && isDark;

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={visibleIsDark ? "Switch to light mode" : "Switch to dark mode"}
      aria-pressed={visibleIsDark}
      className={`grid size-9 place-items-center rounded-lg text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white ${className}`}
    >
      {visibleIsDark ? <Sun size={17} /> : <Moon size={17} />}
    </button>
  );
}
