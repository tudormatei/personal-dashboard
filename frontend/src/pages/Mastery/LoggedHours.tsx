import { useState } from "react";

import Button from "../../components/Button/Button";
import Dialog from "../../components/Dialog/Dialog";
import { Section, SectionHeader } from "../../components/Layout/Layout";
import Select from "../../components/Select/Select";
import ShowMore from "../../components/ShowMore/ShowMore";
import Table from "../../components/Table/Table";
import { SubHeader } from "../../components/Typography/Headings";
import { formatDate, formatNumber } from "../../utils/utils";
import type { Activity } from "./ActivityRow";
import HoursForm, { type HoursValues } from "./HoursForm";

type LoggedHoursProps = {
  activities: Activity[];
  onSave: (
    id: number,
    date: string,
    values: HoursValues,
  ) => Promise<string | null>;
  onDelete: (id: number, date: string) => Promise<string | null>;
};

const PAGE_SIZE = 10;

const LoggedHours = ({ activities, onSave, onDelete }: LoggedHoursProps) => {
  const [editingKey, setEditingKey] = useState("");
  const [shownActivity, setShownActivity] = useState("");
  const [visible, setVisible] = useState(PAGE_SIZE);

  const days = activities
    .filter(({ id }) => !shownActivity || `${id}` === shownActivity)
    .flatMap(({ id, name, history }) =>
      history.map((entry) => ({
        ...entry,
        id,
        name,
        key: `${id}-${entry.date}`,
      })),
    )
    .sort((a, b) => b.date.localeCompare(a.date));
  const edited = days.find(({ key }) => key === editingKey);

  const closeForm = () => setEditingKey("");

  const handleSave = async (id: number, date: string, values: HoursValues) => {
    const failure = await onSave(id, date, values);
    if (!failure) closeForm();
    return failure;
  };

  return (
    <Section>
      <SectionHeader>
        <SubHeader>Logged Hours</SubHeader>
        <Select
          label="Show hours for"
          value={shownActivity}
          onChange={(value) => {
            setShownActivity(value ?? "");
            setVisible(PAGE_SIZE);
          }}
          options={[
            { label: "All Activities", value: "" },
            ...activities.map(({ id, name }) => ({
              label: name,
              value: `${id}`,
            })),
          ]}
        />
      </SectionHeader>

      {edited && (
        <Dialog title={`Edit ${edited.name} Hours`} onClose={closeForm}>
          <HoursForm
            initial={{ hours: edited.hours, entry_date: edited.date }}
            onSave={(values) => handleSave(edited.id, edited.date, values)}
            onCancel={closeForm}
            onDelete={() => onDelete(edited.id, edited.date)}
          />
        </Dialog>
      )}

      <Table
        empty="No hours logged yet"
        headers={[
          "Activity",
          "Date",
          { label: "Hours", className: "number" },
          { label: "Edit", className: "action", hidden: true },
        ]}
      >
        {days.slice(0, visible).map(({ key, name, date, hours }) => (
          <tr key={key}>
            <td className="wrap">{name}</td>
            <td>{formatDate(date)}</td>
            <td className="number">
              {formatNumber(hours)}
            </td>
            <td className="action">
              <Button
                variant="quiet"
                size="small"
                aria-label={`Edit ${name} hours on ${formatDate(date)}`}
                onClick={() => setEditingKey(key)}
              >
                Edit
              </Button>
            </td>
          </tr>
        ))}
      </Table>

      <ShowMore
        remaining={days.length - visible}
        onClick={() => setVisible(visible + 2 * PAGE_SIZE)}
      />
    </Section>
  );
};

export default LoggedHours;
