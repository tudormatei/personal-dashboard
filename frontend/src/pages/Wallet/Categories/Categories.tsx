import { useEffect, useState } from "react";

import Alert from "../../../components/Alert/Alert";
import Button from "../../../components/Button/Button";
import {
  Actions,
  Section,
  SectionHeader,
} from "../../../components/Layout/Layout";
import Loader from "../../../components/Loader/Loader";
import Table from "../../../components/Table/Table";
import Toast from "../../../components/Toast/Toast";
import { HiddenH1, SubHeader } from "../../../components/Typography/Headings";
import { useIsPhone } from "../../../hooks/useIsPhone";
import type { AlertData } from "../../../types/types";
import { formatNumber } from "../../../utils/utils";
import { CategoryCell } from "../Transactions/Transactions.styled";
import WalletView from "../WalletView";
import {
  OWN_TRANSFERS,
  requestBank,
  type CategoriesData,
  type Category,
  type CategoryValues,
  type IgnoredData,
} from "./api";
import CategorizeTransactions from "./CategorizeTransactions";
import EditCategory from "./EditCategory";
import EditOwnTransfers from "./EditOwnTransfers";

const NEW_CATEGORY = 0;
const EDIT_OWN_TRANSFERS = -1;
const OTHER = -2;

const Categories = () => {
  const isPhone = useIsPhone();

  const [data, setData] = useState<CategoriesData | null>(null);
  const [ignored, setIgnored] = useState<string[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [toast, setToast] = useState<AlertData | null>(null);

  useEffect(() => {
    const loadCategories = async () => {
      const [categories, phrases] = await Promise.all([
        requestBank<CategoriesData>("categories", "Failed to load categories"),
        requestBank<IgnoredData>(
          "ignored-phrases",
          "Failed to load own transfers",
        ),
      ]);
      setData(categories.data);
      setIgnored(phrases.data?.phrases ?? null);
      setError(categories.error ?? phrases.error);
    };

    void loadCategories();
  }, []);

  const closeForm = () => setEditingId(null);

  const change = async (
    method: string,
    path: string,
    failure: string,
    success: string,
    payload?: CategoryValues,
  ) => {
    const result = await requestBank<CategoriesData>(
      path,
      failure,
      method,
      payload,
    );
    if (result.error !== null) return result.error;

    setData(result.data);
    closeForm();
    setToast({ text: success, type: "success" });
    return null;
  };

  const saveCategory = (values: CategoryValues, id?: number) =>
    change(
      id ? "PUT" : "POST",
      id ? `categories/${id}` : "categories",
      "Failed to save category",
      `${values.subcategory.trim()} ${id ? "saved" : "added"}`,
      values,
    );

  const deleteCategory = async ({ id, subcategory }: Category) => {
    if (!window.confirm(`Delete ${subcategory} and all its words?`))
      return null;

    return change(
      "DELETE",
      `categories/${id}`,
      "Failed to delete category",
      `${subcategory} deleted`,
    );
  };

  const saveIgnored = async (phrases: string[]) => {
    const result = await requestBank<IgnoredData>(
      "ignored-phrases",
      "Failed to save own transfers",
      "PUT",
      { phrases },
    );
    if (result.error !== null) return result.error;

    const categories = await requestBank<CategoriesData>(
      "categories",
      "Own transfers saved, but failed to load categories",
    );
    if (categories.error !== null) return categories.error;

    setData(categories.data);
    setIgnored(result.data.phrases);
    closeForm();
    setToast({ text: "Own transfers saved", type: "success" });
    return null;
  };

  const edited = data?.categories.find(({ id }) => id === editingId);

  return (
    <>
      <HiddenH1>Wallet Categories</HiddenH1>
      <Toast toast={toast} setToast={setToast} />

      <Actions>
        <WalletView value="/wallet/categories" />
      </Actions>

      {!data && !error && <Loader text="Loading categories..." />}
      {error && <Alert text={error} type="error" />}

      {data && (edited || editingId === NEW_CATEGORY) && (
        <EditCategory
          initial={edited}
          categories={data.categories}
          onSave={(values) => saveCategory(values, edited?.id)}
          onClose={closeForm}
          onDelete={
            edited && !edited.automatic
              ? () => deleteCategory(edited)
              : undefined
          }
        />
      )}

      {ignored && editingId === EDIT_OWN_TRANSFERS && (
        <EditOwnTransfers
          initial={ignored}
          onSave={saveIgnored}
          onClose={closeForm}
        />
      )}

      {data && editingId === OTHER && (
        <CategorizeTransactions
          categories={data.categories}
          onChange={setData}
          onClosedError={(text) => setToast({ text, type: "error" })}
          onClose={closeForm}
        />
      )}

      {data && (
        <Section>
          <SectionHeader>
            <SubHeader>Categories</SubHeader>
            <Actions>
              {data.uncategorized > 0 && (
                <Button onClick={() => setEditingId(OTHER)}>
                  Categorize Other ({formatNumber(data.uncategorized)})
                </Button>
              )}
              <Button
                variant="secondary"
                onClick={() => setEditingId(NEW_CATEGORY)}
              >
                Add Category
              </Button>
            </Actions>
          </SectionHeader>

          <Table
            empty="No categories yet"
            footer={
              <>
                {data.uncategorized > 0 && (
                  <tr>
                    <td className="wide">
                      <CategoryCell category="Other">Other</CategoryCell>
                    </td>
                    <td>{isPhone ? "Other" : "-"}</td>
                    <td className="wide">-</td>
                    <td className="number">
                      {formatNumber(data.uncategorized)}
                    </td>
                    <td className="action">
                      <Button
                        variant="quiet"
                        size="small"
                        aria-label="Edit transactions without a category"
                        onClick={() => setEditingId(OTHER)}
                      >
                        Edit
                      </Button>
                    </td>
                  </tr>
                )}
                {ignored && (
                  <tr>
                    <td className="wide">
                      <CategoryCell category={OWN_TRANSFERS}>
                        {OWN_TRANSFERS}
                      </CategoryCell>
                    </td>
                    <td>{isPhone ? OWN_TRANSFERS : "-"}</td>
                    <td className="truncate wide" title={ignored.join(", ")}>
                      {ignored.join(", ") || "-"}
                    </td>
                    <td className="number">
                      {formatNumber(data.own_transfers)}
                    </td>
                    <td className="action">
                      <Button
                        variant="quiet"
                        size="small"
                        aria-label="Edit own transfers"
                        onClick={() => setEditingId(EDIT_OWN_TRANSFERS)}
                      >
                        Edit
                      </Button>
                    </td>
                  </tr>
                )}
              </>
            }
            headers={[
              { label: "Category", className: "wide" },
              "Subcategory",
              { label: "Words", className: "truncate wide" },
              { label: "Transactions", className: "number" },
              { label: "Edit", className: "action", hidden: true },
            ]}
          >
            {data.categories.map((item) => (
              <tr key={item.id}>
                <td className="wide">
                  <CategoryCell category={item.category}>
                    {item.category}
                  </CategoryCell>
                </td>
                <td>
                  {item.subcategory}
                  {isPhone && <small>{item.category}</small>}
                </td>
                <td className="truncate wide" title={item.words.join(", ")}>
                  {item.words.join(", ") || "-"}
                </td>
                <td className="number">{formatNumber(item.transactions)}</td>
                <td className="action">
                  <Button
                    variant="quiet"
                    size="small"
                    aria-label={`Edit ${item.category}, ${item.subcategory}`}
                    onClick={() => setEditingId(item.id)}
                  >
                    Edit
                  </Button>
                </td>
              </tr>
            ))}
          </Table>
        </Section>
      )}
    </>
  );
};

export default Categories;
