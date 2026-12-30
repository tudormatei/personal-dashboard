import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
} from "react";
import type { IconType } from "react-icons";
import { FaAppleAlt } from "react-icons/fa";
import { FaMoneyBillTrendUp, FaWallet } from "react-icons/fa6";
import { FiAlertCircle, FiArrowRight, FiCheck, FiFile } from "react-icons/fi";
import { GiWeight } from "react-icons/gi";
import { IoMdCloudUpload } from "react-icons/io";
import { LuDumbbell } from "react-icons/lu";

import Alert from "../../components/Alert/Alert";
import { Section, SplitGrid } from "../../components/Layout/Layout";
import Loader from "../../components/Loader/Loader";
import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import { colors } from "../../constants/styling";
import type { operations } from "../../types/api-routes";
import {
  formatBank,
  formatDate,
  formatNumber,
} from "../../utils/utils";
import {
  ChooseButton,
  DropArea,
  HelperText,
  Panel,
  PanelRow,
  Progress,
  RowText,
  RowValue,
} from "./Upload.styled";
import { uploadFile } from "./uploadFile";

type ImportCoverage =
  operations["health_coverage_api_health_coverage_get"]["responses"][200]["content"]["application/json"][number];

type UploadItem = {
  key: number;
  file: File;
  status: string;
  state: "pending" | "done" | "failed";
  progress?: number;
};

const sourceIcons: Record<string, IconType> = {
  Weight: GiWeight,
  Macros: FaAppleAlt,
  Workouts: LuDumbbell,
  XTB: FaMoneyBillTrendUp,
};

const stateIcons = {
  pending: { icon: FiFile, color: colors.textMuted },
  done: { icon: FiCheck, color: colors.charts.profit },
  failed: { icon: FiAlertCircle, color: colors.charts.loss },
};

const Upload = () => {
  const nextKey = useRef(0);
  const queue = useRef(Promise.resolve());

  const [items, setItems] = useState<UploadItem[]>([]);
  const [dragging, setDragging] = useState(false);
  const [coverage, setCoverage] = useState<ImportCoverage[] | null>(null);
  const [coverageFailed, setCoverageFailed] = useState(false);

  const loadCoverage = useCallback(async () => {
    try {
      const responses = await Promise.all([
        fetch("/api/health/coverage"),
        fetch("/api/bank/coverage"),
        fetch("/api/investments/coverage"),
      ]);
      if (responses.some((response) => !response.ok)) throw new Error();

      const [health, bank, investments] = (await Promise.all(
        responses.map((response) => response.json()),
      )) as ImportCoverage[][];
      setCoverage([...health, ...bank, ...investments]);
      setCoverageFailed(false);
    } catch {
      setCoverageFailed(true);
    }
  }, []);

  useEffect(() => {
    loadCoverage();
  }, [loadCoverage]);

  const updateItem = (key: number, changes: Partial<UploadItem>) =>
    setItems((prev) =>
      prev.map((item) => (item.key === key ? { ...item, ...changes } : item)),
    );

  const addFiles = (files: File[]) => {
    const added = files.map((file): UploadItem => ({
      key: nextKey.current++,
      file,
      status: "Waiting",
      state: "pending",
    }));
    setItems((prev) => [...added, ...prev]);

    for (const { key, file } of added) {
      queue.current = queue.current.then(async () => {
        try {
          const status = await uploadFile(file, (status, progress) =>
            updateItem(key, { status, progress }),
          );
          updateItem(key, { status, state: "done" });
          await loadCoverage();
        } catch (error) {
          updateItem(key, {
            status: error instanceof Error ? error.message : "Upload failed",
            state: "failed",
          });
        }
      });
    }
  };

  const handleSelect = (event: ChangeEvent<HTMLInputElement>) => {
    addFiles(Array.from(event.target.files ?? []));
    event.target.value = "";
  };

  const handleDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    addFiles(Array.from(event.dataTransfer.files));
  };

  return (
    <>
      <HiddenH1>Upload</HiddenH1>

      <SplitGrid columns="1fr 1fr">
        <Section>
          <SubHeader>Add Files</SubHeader>

          <DropArea
            dragging={dragging}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={(event) => {
              if (!event.currentTarget.contains(event.relatedTarget as Node))
                setDragging(false);
            }}
            onDrop={handleDrop}
          >
            <input
              type="file"
              multiple
              accept=".zip,.xml,.csv,.xls,.xlsx"
              onChange={handleSelect}
            />
            <IoMdCloudUpload aria-hidden />
            <span>Drop your files here</span>
            <ChooseButton variant="primary">Choose Files</ChooseButton>
            <HelperText>Apple Health export: .zip or .xml</HelperText>
            <HelperText>ING and Revolut statements: .csv, .xls or .xlsx</HelperText>
            <HelperText>XTB report: .zip or .xlsx</HelperText>
          </DropArea>

          {items.length > 0 && (
            <Panel>
              {items.map(({ key, file, status, state, progress }) => {
                const { icon: Icon, color } = stateIcons[state];

                return (
                  <PanelRow key={key}>
                    <Icon aria-hidden style={{ color }} />
                    <RowText>
                      <span>{file.name}</span>
                      <HelperText
                        role="status"
                        style={state === "failed" ? { color } : undefined}
                      >
                        {status}
                      </HelperText>
                    </RowText>
                    {state === "pending" && progress !== undefined && (
                      <Progress style={{ transform: `scaleX(${progress})` }} />
                    )}
                  </PanelRow>
                );
              })}
            </Panel>
          )}
        </Section>

        <Section>
          <SubHeader>Already Imported</SubHeader>

          {!coverage && !coverageFailed && <Loader text="Loading imported data..." />}

          {coverageFailed && (
            <Alert text="Failed to load imported data" type="error" />
          )}

          {coverage && (
            <Panel>
              {coverage.length === 0 && (
                <PanelRow>
                  <FiFile aria-hidden />
                  <HelperText>No files imported yet</HelperText>
                </PanelRow>
              )}
              {coverage.map((entry) => {
                const Icon = sourceIcons[entry.source] ?? FaWallet;

                return (
                  <PanelRow key={entry.source}>
                    <Icon aria-hidden />
                    <RowText>
                      <strong>{formatBank(entry.source)}</strong>
                      <HelperText>
                        {formatNumber(entry.records)} records
                      </HelperText>
                    </RowText>
                    <RowValue>
                      <HelperText>
                        {formatDate(entry.first_date)}
                      </HelperText>
                      <FiArrowRight role="img" aria-label="to" />
                      <span>{formatDate(entry.last_date)}</span>
                    </RowValue>
                  </PanelRow>
                );
              })}
            </Panel>
          )}
        </Section>
      </SplitGrid>
    </>
  );
};

export default Upload;
