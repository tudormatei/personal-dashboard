import { Fragment, type FC, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import ErrorBoundary from "../components/ErrorBoundary/ErrorBoundary";
import {
  LayoutContainer,
  Sidebar,
  SidebarItem,
  SidebarLabel,
  ContentArea,
  Separator,
} from "./AppLayout.styled";
import { FaAppleAlt, FaPiggyBank, FaTrophy } from "react-icons/fa";
import { GiWeight } from "react-icons/gi";
import { LuDumbbell } from "react-icons/lu";
import { FaMoneyBillTrendUp } from "react-icons/fa6";
import { IoMdCloudUpload } from "react-icons/io";
import { FaHome } from "react-icons/fa";
import { FaWallet } from "react-icons/fa6";

const tabGroups = [
  [
    { to: "/", name: "Home", Icon: FaHome },
    { to: "/upload", name: "Upload", Icon: IoMdCloudUpload },
  ],
  [
    { to: "/weight", name: "Weight", Icon: GiWeight },
    { to: "/macros", name: "Macros", Icon: FaAppleAlt },
    { to: "/workouts", name: "Workouts", Icon: LuDumbbell },
  ],
  [
    { to: "/investments", name: "Investments", Icon: FaMoneyBillTrendUp },
    { to: "/wallet", name: "Wallet", Icon: FaWallet },
    { to: "/salary", name: "Salary", Icon: FaPiggyBank },
  ],
  [{ to: "/mastery", name: "Mastery", Icon: FaTrophy }],
];

type AppLayoutProps = {
  children: ReactNode;
};

const AppLayout: FC<AppLayoutProps> = ({ children }) => {
  const { pathname } = useLocation();

  return (
    <LayoutContainer>
      <Sidebar aria-label="Main">
        {tabGroups.map((tabs, index) => (
          <Fragment key={tabs[0].to}>
            {index > 0 && <Separator />}
            {tabs.map(({ to, name, Icon }) => {
              const active =
                to === "/" ? pathname === "/" : pathname.startsWith(to);

              return (
                <SidebarItem
                  key={to}
                  to={to}
                  active={active}
                  aria-label={name}
                  aria-current={active ? "page" : undefined}
                >
                  <Icon size={22} aria-hidden />
                  <SidebarLabel active={active}>{name}</SidebarLabel>
                </SidebarItem>
              );
            })}
          </Fragment>
        ))}
      </Sidebar>

      <ContentArea>
        <ErrorBoundary key={pathname}>{children}</ErrorBoundary>
      </ContentArea>
    </LayoutContainer>
  );
};

export default AppLayout;
