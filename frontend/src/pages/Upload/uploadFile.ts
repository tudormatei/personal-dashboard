import type { operations } from "../../types/api-routes";
import { formatNumber } from "../../utils/utils";

type HealthResult =
  operations["upload_health_api_health__post"]["responses"][201]["content"]["application/json"];

type XtbResult =
  operations["upload_xtb_api_investments_xtb_post"]["responses"][201]["content"]["application/json"];

type BankResult =
  operations["upload_bank_api_bank__post"]["responses"][201]["content"]["application/json"];

const send = (
  url: string,
  field: string,
  file: File,
  onProgress: (status: string, progress: number) => void,
) =>
  new Promise<XMLHttpRequest>((resolve, reject) => {
    const formData = new FormData();
    formData.append(field, file);

    const request = new XMLHttpRequest();
    request.open("POST", url);
    request.responseType = "json";
    request.upload.onprogress = ({ loaded, total }) =>
      onProgress(
        `Uploading ${Math.floor((loaded / total) * 100)}%`,
        loaded / total,
      );
    request.upload.onload = () => onProgress("Processing", 1);
    request.onload = () => resolve(request);
    request.onerror = () =>
      reject(new Error("Upload failed, could not reach the server"));
    request.send(formData);
  });

const ZIP_DIRECTORY_BYTES = 65536;

const isXtbArchive = async (file: File, extension: string) =>
  extension === "zip" &&
  (await file.slice(-ZIP_DIRECTORY_BYTES).text()).includes(".xlsx");

const describeResult = ({
  imported,
  duplicates,
  ignored = 0,
}: XtbResult & Partial<BankResult>) =>
  [
    `${formatNumber(imported)} added`,
    duplicates > 0 && `${formatNumber(duplicates)} already imported`,
    ignored > 0 && `${formatNumber(ignored)} skipped (savings accounts)`,
  ]
    .filter(Boolean)
    .join(", ");

export const uploadFile = async (
  file: File,
  onProgress: (status: string, progress: number) => void,
): Promise<string> => {
  const extension = file.name.split(".").pop()?.toLowerCase() ?? "";
  if (!["zip", "xml", "csv", "xls", "xlsx"].includes(extension))
    throw new Error("Not supported, use .zip, .xml, .csv, .xls or .xlsx");

  const isXtb = await isXtbArchive(file, extension);
  const isHealth = !isXtb && ["zip", "xml"].includes(extension);

  onProgress("Uploading 0%", 0);
  const [url, field] = isXtb
    ? ["/api/investments/xtb", "file"]
    : isHealth
      ? ["/api/health/", "file"]
      : extension === "xlsx"
        ? ["/api/uploads/excel", "file"]
        : ["/api/bank/", "files"];
  const { status, response } = await send(url, field, file, onProgress);

  if (status === 201)
    return isHealth
      ? `${formatNumber((response as HealthResult).imported)} records imported`
      : describeResult(response as XtbResult | BankResult);

  if (status === 413)
    throw new Error(
      extension === "xml"
        ? "Larger than 200 MB, upload the .zip from your iPhone instead"
        : "Larger than 200 MB",
    );

  if (status === 400) throw new Error((response as { detail: string }).detail);

  throw new Error("Upload failed");
};
