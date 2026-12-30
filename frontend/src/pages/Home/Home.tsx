import type { IconType } from "react-icons";
import {
  FaAppleAlt,
  FaChevronRight,
  FaPiggyBank,
  FaTrophy,
} from "react-icons/fa";
import { FaMoneyBillTrendUp, FaWallet } from "react-icons/fa6";
import { GiWeight } from "react-icons/gi";
import { LuDumbbell } from "react-icons/lu";
import { Section } from "../../components/Layout/Layout";
import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import {
  Item,
  ItemDescription,
  ItemHeader,
  ItemIcon,
  ItemLink,
  ItemTitle,
  Panel,
} from "./Home.styled";

type PageLink = {
  to: string;
  title: string;
  description: string;
  icon: IconType;
};

type PageGroup = {
  id: string;
  title: string;
  pages: PageLink[];
};

const groups: PageGroup[] = [
  {
    id: "health",
    title: "Health",
    pages: [
      {
        to: "/weight",
        title: "Weight",
        description:
          "Daily weigh-ins with 7, 30 and 90-day averages, goal progress and estimated maintenance calories.",
        icon: GiWeight,
      },
      {
        to: "/macros",
        title: "Macros",
        description:
          "Calories, protein, carbs, fat and fiber for each day, with averages and totals.",
        icon: FaAppleAlt,
      },
      {
        to: "/workouts",
        title: "Workouts",
        description:
          "Training calendar, streaks, and sessions by weekday, week and month.",
        icon: LuDumbbell,
      },
    ],
  },
  {
    id: "finance",
    title: "Finance",
    pages: [
      {
        to: "/investments",
        title: "Investments",
        description:
          "Interactive Brokers and XTB positions, returns, cash flows and Monte Carlo projections.",
        icon: FaMoneyBillTrendUp,
      },
      {
        to: "/wallet",
        title: "Wallet",
        description:
          "Bank transactions, cash flow, spending by category and recurring payments.",
        icon: FaWallet,
      },
      {
        to: "/salary",
        title: "Salary",
        description:
          "A monthly budget split into categories, with expenses tracked against each one.",
        icon: FaPiggyBank,
      },
    ],
  },
  {
    id: "skills",
    title: "Skills",
    pages: [
      {
        to: "/mastery",
        title: "Mastery",
        description:
          "Hours logged toward long-term skills, with streaks, ranks and milestones.",
        icon: FaTrophy,
      },
    ],
  },
];

const Home = () => (
  <>
    <HiddenH1>Home</HiddenH1>
    {groups.map(({ id, title, pages }) => (
      <Section key={id} aria-labelledby={`${id}-title`}>
        <SubHeader id={`${id}-title`}>{title}</SubHeader>
        <Panel>
          {pages.map(({ to, title: pageTitle, description, icon: Icon }) => (
            <Item key={to}>
              <ItemLink to={to}>
                <ItemIcon>
                  <Icon aria-hidden />
                </ItemIcon>
                <ItemHeader>
                  <ItemTitle>{pageTitle}</ItemTitle>
                  <FaChevronRight aria-hidden />
                </ItemHeader>
                <ItemDescription>{description}</ItemDescription>
              </ItemLink>
            </Item>
          ))}
        </Panel>
      </Section>
    ))}
  </>
);

export default Home;
