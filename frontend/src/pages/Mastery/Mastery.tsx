import { useEffect, useState } from "react";

import Alert from "../../components/Alert/Alert";
import Button from "../../components/Button/Button";
import Card from "../../components/Card/Card";
import Dialog from "../../components/Dialog/Dialog";
import DateInput from "../../components/DateInput/DateInput";
import {
  Actions,
  DashboardGrid,
  Section,
  SectionHeader,
  SplitGrid,
} from "../../components/Layout/Layout";
import Loader from "../../components/Loader/Loader";
import Table from "../../components/Table/Table";
import Toast from "../../components/Toast/Toast";
import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import { useIsPhone } from "../../hooks/useIsPhone";
import type { operations } from "../../types/api-routes";
import type { AlertData } from "../../types/types";
import { formatDate, formatNumber, toInputDate } from "../../utils/utils";
import ActivityForm, { type ActivityValues } from "./ActivityForm";
import ActivityRow, { type Activity } from "./ActivityRow";
import HoursChart from "./HoursChart";
import type { HoursValues } from "./HoursForm";
import LoggedHours from "./LoggedHours";
import { LogDate } from "./Mastery.styled";

type LogHoursRequest =
  operations["log_activity_hours_api_mastery__activity_id__log_post"]["requestBody"]["content"]["application/json"];

const NEW_ACTIVITY = 0;

const sumHours = (
  activities: Activity[],
  hours: (activity: Activity) => number,
) =>
  `${formatNumber(
    activities.reduce((sum, activity) => sum + hours(activity), 0),
  )} h`;

const Mastery = () => {
  const isPhone = useIsPhone();

  const [activities, setActivities] = useState<Activity[] | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [logDate, setLogDate] = useState("");
  const [error, setError] = useState("");
  const [toast, setToast] = useState<AlertData | null>(null);

  const today = toInputDate(new Date());

  useEffect(() => {
    const loadActivities = async () => {
      try {
        const response = await fetch("/api/mastery/");
        if (!response.ok) throw new Error();
        setActivities((await response.json()) as Activity[]);
      } catch {
        setError("Failed to load activities");
      }
    };

    loadActivities();
  }, []);

  const send = async (
    method: string,
    path: string,
    failure: string,
    payload?: object,
  ): Promise<string | null> => {
    try {
      const response = await fetch(`/api/mastery/${path}`, {
        method,
        headers: { "Content-Type": "application/json" },
        body: payload && JSON.stringify(payload),
      });

      if (!response.ok) {
        const { detail } = (await response.json()) as { detail: unknown };
        return typeof detail === "string" ? detail : failure;
      }

      if (response.status !== 204) {
        const saved = (await response.json()) as Activity;
        setActivities((prev) =>
          prev?.some(({ id }) => id === saved.id)
            ? prev.map((item) => (item.id === saved.id ? saved : item))
            : [saved, ...(prev ?? [])],
        );
      }
      return null;
    } catch {
      return failure;
    }
  };

  const closeForm = () => setEditingId(null);

  const showSuccess = (text: string) => setToast({ text, type: "success" });

  const addActivity = async (values: ActivityValues) => {
    const failure = await send(
      "POST",
      "",
      "Failed to add activity",
      values,
    );
    if (failure) return failure;

    closeForm();
    showSuccess(`${values.name} added`);
    return null;
  };

  const editActivity = async (
    id: number,
    { name, max_hours }: ActivityValues,
  ) => {
    const failure = await send(
      "PUT",
      `${id}`,
      "Failed to save activity",
      { name, max_hours },
    );
    if (failure) return failure;

    closeForm();
    showSuccess(`${name} saved`);
    return null;
  };

  const deleteActivity = async ({ id, name }: Activity) => {
    if (!window.confirm(`Delete ${name} and all its logged hours?`))
      return null;

    const failure = await send(
      "DELETE",
      `${id}`,
      "Failed to delete activity",
    );
    if (failure) return failure;

    closeForm();
    setActivities((prev) => prev?.filter((item) => item.id !== id) ?? null);
    showSuccess(`${name} deleted`);
    return null;
  };

  const logHours = async ({ id, name }: Activity, hours: number) => {
    const date = logDate || today;
    const payload: LogHoursRequest = {
      hours,
      entry_date: date === today ? undefined : date,
    };
    const failure = await send(
      "POST",
      `${id}/log`,
      "Failed to log hours",
      payload,
    );
    if (failure) {
      setToast({ text: failure, type: "error" });
      return false;
    }

    setLogDate("");
    showSuccess(
      `Logged ${formatNumber(hours)} h of ${name}` +
        (date === today ? "" : ` on ${formatDate(date)}`),
    );
    return true;
  };

  const editDay = async (id: number, date: string, values: HoursValues) => {
    const failure = await send(
      "PUT",
      `${id}/history/${date}`,
      "Failed to save logged hours",
      values,
    );
    if (!failure) showSuccess("Logged hours saved");
    return failure;
  };

  const deleteDay = async (id: number, date: string) => {
    if (!window.confirm(`Delete the hours logged on ${formatDate(date)}?`))
      return null;

    const failure = await send(
      "DELETE",
      `${id}/history/${date}`,
      "Failed to delete logged hours",
    );
    if (!failure) showSuccess("Logged hours deleted");
    return failure;
  };

  const edited = activities?.find(({ id }) => id === editingId);

  const logDateField = (
    <LogDate>
      Log hours for
      <DateInput max={today} value={logDate || today} onChange={setLogDate} />
    </LogDate>
  );

  return (
    <>
      <HiddenH1>Mastery</HiddenH1>
      <Toast toast={toast} setToast={setToast} />

      {(edited || editingId === NEW_ACTIVITY) && (
        <Dialog
          title={edited ? "Edit Activity" : "Add Activity"}
          onClose={closeForm}
        >
          <ActivityForm
            initial={edited}
            onSave={(values) =>
              edited ? editActivity(edited.id, values) : addActivity(values)
            }
            onCancel={closeForm}
            onDelete={edited && (() => deleteActivity(edited))}
          />
        </Dialog>
      )}

      {!activities && !error && <Loader text="Loading activities..." />}

      {activities && (
        <Section>
          <SubHeader>Summary</SubHeader>
          <DashboardGrid>
            <Card
              title="Today"
              value={sumHours(activities, ({ stats }) => stats.today_hours)}
            />
            <Card
              title="Last 7 Days"
              value={sumHours(activities, ({ stats }) => stats.weekly_hours)}
            />
            <Card
              title="Last 30 Days"
              value={sumHours(activities, ({ stats }) => stats.monthly_hours)}
            />
            <Card
              title="Total"
              value={sumHours(activities, ({ total_hours }) => total_hours)}
            />
          </DashboardGrid>
        </Section>
      )}

      {error && <Alert text={error} type="error" />}

      {activities && (
        <>
          <Section>
            <SectionHeader>
              <SubHeader>Activities</SubHeader>
              <Actions>
                {!isPhone && logDateField}
                <Button
                  variant="secondary"
                  onClick={() => setEditingId(NEW_ACTIVITY)}
                >
                  Add Activity
                </Button>
              </Actions>
            </SectionHeader>
            {isPhone && logDateField}

            <Table
              empty="No activities yet"
              headers={[
                "Activity",
                { label: "Rank", className: "wide wider" },
                { label: "Next Rank", className: "wide wider" },
                { label: "Hours", className: "number" },
                { label: "Goal", className: "number wide wider" },
                { label: "%", className: "number" },
                { label: "Streak (days)", className: "number wide wider" },
                { label: "Log Hours", className: "action", hidden: isPhone },
                { label: "Edit", className: "action", hidden: true },
              ]}
            >
              {activities.map((activity) => (
                <ActivityRow
                  key={activity.id}
                  activity={activity}
                  onLog={(hours) => logHours(activity, hours)}
                  onEdit={() => setEditingId(activity.id)}
                />
              ))}
            </Table>
          </Section>

          {activities.some(({ history }) => history.length > 0) && (
            <SplitGrid>
              <Section>
                <SectionHeader>
                  <SubHeader>Hours per Month</SubHeader>
                </SectionHeader>
                <HoursChart activities={activities} />
              </Section>

              <LoggedHours
                activities={activities}
                onSave={editDay}
                onDelete={deleteDay}
              />
            </SplitGrid>
          )}
        </>
      )}
    </>
  );
};

export default Mastery;
