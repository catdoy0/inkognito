import { List, House, ShoppingCart, ScanFace, Printer, Wallet, Settings2 } from "lucide-react";
import type { LucideIcon } from "lucide-react";

import type { Role } from "@/types/auth";
import { DASHBOARD_ROUTES } from "./routes";

export interface DashboardSidebarItem {
  label: string;
  href: string;
  icon: LucideIcon;
}

export interface DashboardSidebarSection {
  label: string;
  items: DashboardSidebarItem[];
}

const home = { label: "Home", href: DASHBOARD_ROUTES.ROOT, icon: House };
const print = { label: "Print", href: DASHBOARD_ROUTES.PRINT, icon: Printer };
const aiCrop = { label: "AI Crop", href: DASHBOARD_ROUTES.AI_CROP, icon: ScanFace };
const orderSummary = { label: "Order Summary", href: DASHBOARD_ROUTES.ORDER_SUMMARY, icon: ShoppingCart };
const myOrders = { label: "My Orders", href: DASHBOARD_ROUTES.MY_ORDERS, icon: List };
const creditBalance = { label: "Credit Balance", href: DASHBOARD_ROUTES.CREDIT_BALANCE, icon: Wallet };
const accountSettings = { label: "Account Settings", href: DASHBOARD_ROUTES.ACCOUNT_SETTINGS, icon: Settings2 };

const testPrint = { label: "Test Print", href: DASHBOARD_ROUTES.TESTPRINT, icon: Printer };

const userSections: DashboardSidebarSection[] = [
  { label: "", items: [home, print, aiCrop, orderSummary, myOrders, creditBalance, accountSettings, testPrint] },
];

const administratorSections: DashboardSidebarSection[] = [
  { label: "Workspace", items: [home] },
  { label: "Manage", items: [] },
];

export const dashboardSectionsByRole: Record<Role, DashboardSidebarSection[]> = {
  ADMIN: administratorSections,
  USER: userSections,
  GUEST: userSections,
};

export function getNavLabel(role: Role, pathname: string): string {
  for (const section of dashboardSectionsByRole[role]) {
    const item = section.items.find((entry) => entry.href === pathname);
    if (item) return item.label;
  }

  return "Dashboard";
}
