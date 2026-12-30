
import { Fragment, useEffect, useMemo, useState } from "react";
import {
  LayoutDashboard,
  ChartColumn,
  Gauge,
  Images,
  ShieldCheck,
  BookOpen,
  FileDown,
  Menu,
  Activity,
  LockKeyhole,
  Zap,
  Database,
  Clock,
  HardDrive,
  CheckCircle2,
  Info,
  RefreshCw,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

import { getDashboardData } from "./api";
import "./App.css";

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Algorithm Comparison", icon: ChartColumn },
  { name: "Performance Analysis", icon: Gauge },
  { name: "Image-Level Analysis", icon: Images },
  { name: "Dataset Analysis", icon: Images },
  { name: "Security Verification", icon: ShieldCheck },
  { name: "Methodology", icon: BookOpen },
  { name: "Reports", icon: FileDown },
];

const API_BASE_URL = "http://127.0.0.1:8000";

function toNumber(value, fallback = 0) {
  const number = Number(value);
  return Number.isFinite(number) ? number : fallback;
}

function toBoolean(value) {
  if (typeof value === "boolean") return value;

  if (typeof value === "number") {
    return value === 1;
  }

  if (typeof value === "string") {
    return ["true", "1", "yes"].includes(value.trim().toLowerCase());
  }

  return false;
}

function formatAlgorithms(summary = []) {
  return summary.map((item) => ({
    name: item.algorithm,

    encryption: toNumber(item.mean_encryption_time_seconds),
    decryption: toNumber(item.mean_decryption_time_seconds),

    encThroughput: toNumber(item.mean_encryption_throughput_MB_s),
    decThroughput: toNumber(item.mean_decryption_throughput_MB_s),

    overhead: toNumber(item.mean_overhead_bytes),
    verification: toNumber(item.verification_rate_percent),

    verified: toNumber(item.verified_measurements),
    total: toNumber(item.total_measurements),

    images: toNumber(item.common_images),
    trialsPerImage: toNumber(item.average_measurements_per_image),

    benchmarkGroup: item.benchmark_group || "Not specified",
    dataRepresentation: item.data_representation || "Not specified",
    operationsPerTrial: toNumber(item.operations_per_trial, 0),

    authenticationSupported: toBoolean(item.authentication_supported),
    tamperingTestRecorded: toBoolean(item.tampering_test_recorded),

    overheadInterpretation:
      item.overhead_interpretation || "Not specified",

    verificationInterpretation:
      item.verification_interpretation || "Not specified",
  }));
}

function makeThroughputData(algorithms) {
  return algorithms.map((algorithm) => ({
    name: algorithm.name,
    encryption: algorithm.encThroughput,
    decryption: algorithm.decThroughput,
  }));
}

function makeTimingData(algorithms) {
  return algorithms.map((algorithm) => ({
    name: algorithm.name,
    encryption: algorithm.encryption,
    decryption: algorithm.decryption,
  }));
}

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const data = await getDashboardData();
      setDashboardData(data);
    } catch (err) {
      setError(err.message || "Could not connect to the backend.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  const algorithms = useMemo(
    () => formatAlgorithms(dashboardData?.summary || []),
    [dashboardData]
  );

  // Retain the conventional AEAD group for workload-specific statistics.
  const comparableAlgorithms = useMemo(
    () =>
      algorithms.filter(
        (algorithm) =>
          algorithm.benchmarkGroup === "Raw TIFF file bytes"
      ),
    [algorithms]
  );

  const lightweightAlgorithm = algorithms.find(
    (algorithm) =>
      algorithm.name === "Lightweight-Image-Encryption"
  );

  const dataset = dashboardData?.dataset || {
    total_images: 0,
    images: [],
  };

  // IMPORTANT: Both graph datasets now include ALL FOUR algorithms.
  const throughputData = makeThroughputData(algorithms);
  const timingData = makeTimingData(algorithms);

  return (
    <div className="app-container">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={25} />
          </div>

          <div>
            <h2>DataShield</h2>
            <span>RESEARCH ANALYTICS</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">MAIN MENU</p>

          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? "active" : ""
                }`}
                onClick={() => {
                  setActivePage(item.name);
                  setSidebarOpen(false);
                }}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </div>

        <div className="sidebar-footer">
          <div className="footer-icon">
            <Activity size={18} />
          </div>

          <div>
            <strong>Research Project</strong>
            <span>Image Encryption Analysis</span>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <button
            className="mobile-menu"
            onClick={() => setSidebarOpen(!sidebarOpen)}
            aria-label="Toggle navigation"
          >
            <Menu size={23} />
          </button>

          <div className="breadcrumb">
            <span>DataShield</span>
            <span>/</span>
            <strong>{activePage}</strong>
          </div>

          <div className="topbar-right">
            <span className="research-status">
              <span className="status-dot" />
              {loading
                ? "Loading results"
                : error
                  ? "Connection issue"
                  : "Live CSV data"}
            </span>

            <button
              className="icon-button"
              aria-label="Refresh research data"
              onClick={loadDashboard}
            >
              <RefreshCw size={18} />
            </button>
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">IMAGE ENCRYPTION RESEARCH</p>
              <h1>{activePage}</h1>
              <p className="page-description">
                Performance evaluation of lightweight and conventional
                image encryption algorithms.
              </p>
            </div>
          </div>

          {loading && (
            <section className="content-card">
              Loading research results from the backend...
            </section>
          )}

          {!loading && error && (
            <section className="content-card">
              <h3>Unable to load research data</h3>
              <p>{error}</p>
              <p>
                Check that FastAPI is running at http://127.0.0.1:8000.
              </p>

              <button
                className="nav-item active"
                onClick={loadDashboard}
              >
                <RefreshCw size={17} />
                Try again
              </button>
            </section>
          )}

          {!loading && !error && dashboardData && (
            <>
              {activePage === "Overview" && (
                <OverviewPage
                  algorithms={algorithms}
                  dataset={dataset}
                  throughputData={throughputData}
                  lightweightAlgorithm={lightweightAlgorithm}
                />
              )}

              {activePage === "Algorithm Comparison" && (
                <ComparisonPage
                  algorithms={algorithms}
                  comparableAlgorithms={comparableAlgorithms}
                  throughputData={throughputData}
                />
              )}

              {activePage === "Performance Analysis" && (
                <PerformancePage
                  comparableAlgorithms={comparableAlgorithms}
                  timingData={timingData}
                  throughputData={throughputData}
                />
              )}

              {activePage === "Image-Level Analysis" && (
  <ImageLevelPage imageLevel={dashboardData.image_level || []} />
)}

              {activePage === "Dataset Analysis" && (
                <DatasetPage dataset={dataset} />
              )}

              {activePage === "Security Verification" && (
                <SecurityPage
                  algorithms={algorithms}
                  trials={dashboardData.trials || []}
                />
              )}

              {activePage === "Methodology" && <MethodologyPage />}

              {activePage === "Reports" && <ReportsPage />}
            </>
          )}

          <footer className="page-footer">
            DataShield Research Dashboard · Image Encryption Performance Evaluation
          </footer>
        </div>
      </main>
    </div>
  );
}

function OverviewPage({
  algorithms,
  dataset,
  throughputData,
  lightweightAlgorithm,
}) {
  const totalVerified = algorithms.reduce(
    (sum, item) => sum + item.verified,
    0
  );

  const totalRecords = algorithms.reduce(
    (sum, item) => sum + item.total,
    0
  );

  const overallRate = totalRecords
    ? (totalVerified / totalRecords) * 100
    : 0;

  const trialsPerImage = algorithms.length
    ? algorithms[0].trialsPerImage
    : 0;

  return (
    <>
      <section className="stats-grid">
        <StatCard
          icon={Images}
          title="Dataset Images"
          value={dataset.total_images}
          description="TIFF images evaluated"
          color="blue"
        />

        <StatCard
          icon={LockKeyhole}
          title="Algorithms Tested"
          value={String(algorithms.length).padStart(2, "0")}
          description="Encryption implementations"
          color="purple"
        />

        <StatCard
          icon={Activity}
          title="Trials Per Image"
          value={trialsPerImage}
          description="10 trials per image; operations differ"
          color="orange"
        />

        <StatCard
          icon={ShieldCheck}
          title="Verification Rate"
          value={`${overallRate.toFixed(1)}%`}
          description={`${totalVerified} of ${totalRecords} trial records`}
          color="green"
        />
      </section>

      <ChartCard
        title="Encryption and Decryption Throughput – All Four Algorithms"
        description="Combined throughput results for AES-256-GCM, ChaCha20-Poly1305, ASCON-AEAD128 and Lightweight Image Encryption."
      >
        <ThroughputChart data={throughputData} />
      </ChartCard>

      {lightweightAlgorithm && (
        <LightweightSummary algorithm={lightweightAlgorithm} />
      )}

      <AlgorithmTable algorithms={algorithms} />
    </>
  );
}

function ComparisonPage({
  algorithms,
  comparableAlgorithms,
  throughputData,
}) {
  const fastestEncryption = [...comparableAlgorithms].sort(
    (a, b) => a.encryption - b.encryption
  )[0];

  const fastestDecryption = [...comparableAlgorithms].sort(
    (a, b) => a.decryption - b.decryption
  )[0];

  const highestThroughput = [...comparableAlgorithms].sort(
    (a, b) => b.encThroughput - a.encThroughput
  )[0];

  const overallRate = comparableAlgorithms.length
    ? comparableAlgorithms.reduce(
        (sum, item) => sum + item.verification,
        0
      ) / comparableAlgorithms.length
    : 0;

  return (
    <>
      <section className="stats-grid">
        <StatCard
          icon={Zap}
          title="Fastest Encryption"
          value={fastestEncryption?.name || "—"}
          description={
            fastestEncryption
              ? `${fastestEncryption.encryption.toFixed(8)} seconds`
              : "No data"
          }
          color="blue"
        />

        <StatCard
          icon={Clock}
          title="Fastest Decryption"
          value={fastestDecryption?.name || "—"}
          description={
            fastestDecryption
              ? `${fastestDecryption.decryption.toFixed(8)} seconds`
              : "No data"
          }
          color="purple"
        />

        <StatCard
          icon={Activity}
          title="Highest Throughput"
          value={
            highestThroughput
              ? highestThroughput.encThroughput.toFixed(2)
              : "—"
          }
          description={
            highestThroughput
              ? `${highestThroughput.name} · MB/s encryption`
              : "No data"
          }
          color="orange"
        />

        <StatCard
          icon={ShieldCheck}
          title="Average Verification"
          value={`${overallRate.toFixed(1)}%`}
          description="Mean verification rate of the three raw-byte benchmarks"
          color="green"
        />
      </section>

      <section className="content-card explanation-card">
        <Info size={22} />
        <div>
          <h3>Comparison scope</h3>
          <p>
            The graphs display all four experimental implementations.
            AES-256-GCM, ChaCha20-Poly1305 and ASCON-AEAD128 process
            raw TIFF file bytes using 20 operations per trial.
            Lightweight Image Encryption processes decoded pixel
            arrays using one operation per trial.
          </p>
          <p>
            Therefore, the combined graphs provide a visual comparison
            of the measured results, but the different workloads must
            be considered when interpreting the performance values.
            The fastest-algorithm summary statistics above cover only
            the three raw-byte benchmarks.
          </p>
        </div>
      </section>

      <ChartCard
        title="Encryption Throughput – All Four Algorithms"
        description="Comparison of measured encryption throughput across all four implementations."
      >
        <ThroughputChart
          data={throughputData}
          onlyEncryption
        />
      </ChartCard>

      <ChartCard
        title="Decryption Throughput – All Four Algorithms"
        description="Comparison of measured decryption throughput across all four implementations."
      >
        <ThroughputChart
          data={throughputData}
          onlyDecryption
        />
      </ChartCard>

      <AlgorithmTable algorithms={algorithms} />
    </>
  );
}

function PerformancePage({
  comparableAlgorithms,
  timingData,
  throughputData,
}) {
  const fastestEncryption = [...comparableAlgorithms].sort(
    (a, b) => a.encryption - b.encryption
  )[0];

  const fastestDecryption = [...comparableAlgorithms].sort(
    (a, b) => a.decryption - b.decryption
  )[0];

  return (
    <>
      <section className="stats-grid">
        <StatCard
          icon={Clock}
          title="Lowest Encryption Time"
          value={
            fastestEncryption
              ? `${fastestEncryption.encryption.toFixed(8)} s`
              : "—"
          }
          description={fastestEncryption?.name || "No data"}
          color="blue"
        />

        <StatCard
          icon={Clock}
          title="Lowest Decryption Time"
          value={
            fastestDecryption
              ? `${fastestDecryption.decryption.toFixed(8)} s`
              : "—"
          }
          description={fastestDecryption?.name || "No data"}
          color="purple"
        />

        <StatCard
          icon={HardDrive}
          title="AES / ChaCha Overhead"
          value="28 bytes"
          description="12-byte nonce + 16-byte authentication tag"
          color="orange"
        />

        <StatCard
          icon={Database}
          title="ASCON Overhead"
          value="32 bytes"
          description="16-byte nonce + 16-byte authentication tag"
          color="green"
        />
      </section>

      <ChartCard
        title="Average Encryption Time – All Four Algorithms"
        description="Mean encryption time per operation for all four implementations. Logarithmic scale is used."
      >
        <TimingChart
          data={timingData}
          dataKey="encryption"
        />
      </ChartCard>

      <ChartCard
        title="Average Decryption Time – All Four Algorithms"
        description="Mean decryption time per operation for all four implementations. Logarithmic scale is used."
      >
        <TimingChart
          data={timingData}
          dataKey="decryption"
        />
      </ChartCard>

      <ChartCard
        title="Encryption and Decryption Throughput – All Four Algorithms"
        description="Combined encryption and decryption throughput comparison across all four implementations."
      >
        <ThroughputChart data={throughputData} />
      </ChartCard>

      <section className="content-card explanation-card">
        <Info size={20} />
        <div>
          <h3>Understanding the measurements</h3>
          <p>
            Throughput represents the amount of input data processed
            per second. Encryption and decryption times represent
            average measured time per operation. These figures describe
            the tested software implementations and experimental
            environment, not hardware-independent algorithm speeds.
          </p>
          <p>
            The Lightweight experiment uses decoded image pixel arrays,
            whereas the other three experiments use raw TIFF file bytes.
            Its timing and throughput therefore should not be directly
            interpreted as an apples-to-apples ranking against the
            other implementations.
          </p>
        </div>
      </section>
    </>
  );
}

function LightweightSummary({ algorithm }) {
  return (
    <section className="content-card">
      <div className="card-heading">
        <div>
          <h3>Lightweight Image Encryption — Experimental Results</h3>
          <p>
            Measurements using decoded image pixel arrays rather than
            raw TIFF file bytes.
          </p>
        </div>
        <span className="chart-badge">Separate workload</span>
      </div>

      <section className="stats-grid">
        <StatCard
          icon={Clock}
          title="Encryption Time"
          value={`${algorithm.encryption.toFixed(6)} s`}
          description="Mean time per operation"
          color="blue"
        />

        <StatCard
          icon={Clock}
          title="Decryption Time"
          value={`${algorithm.decryption.toFixed(6)} s`}
          description="Mean time per operation"
          color="purple"
        />

        <StatCard
          icon={Activity}
          title="Encryption Throughput"
          value={`${algorithm.encThroughput.toFixed(2)} MB/s`}
          description="Decoded pixel-array workload"
          color="orange"
        />

        <StatCard
          icon={CheckCircle2}
          title="Reconstruction Verification"
          value={`${algorithm.verification.toFixed(1)}%`}
          description={`${algorithm.verified} / ${algorithm.total} trial records`}
          color="green"
        />
      </section>

      <div className="explanation-card">
        <Info size={20} />
        <div>
          <h3>Experimental interpretation</h3>
          <p>
            This implementation processes decoded image pixel arrays.
            It used 10 trials per image with one operation per trial.
            Key-generation and context-initialization times were
            recorded separately and excluded from encryption and
            decryption timings.
          </p>
          <p>
            The reported zero-byte array-size difference is not
            cryptographic container or storage overhead. This
            implementation does not provide an authentication
            mechanism or authenticated tamper detection.
          </p>
        </div>
      </div>
    </section>
  );
}


function ImageLevelPage({ imageLevel = [] }) {
  const [selectedImage, setSelectedImage] = useState("");
  const [search, setSearch] = useState("");

  const algorithmOrder = [
    "AES-256-GCM",
    "ChaCha20-Poly1305",
    "ASCON-AEAD128",
    "Lightweight-Image-Encryption",
  ];

  const algorithmLabels = {
    "AES-256-GCM": "AES-256-GCM",
    "ChaCha20-Poly1305": "ChaCha20",
    "ASCON-AEAD128": "ASCON",
    "Lightweight-Image-Encryption": "Lightweight",
  };

  const imageNames = useMemo(
    () =>
      [...new Set(imageLevel.map((row) => row.filename))]
        .filter(Boolean)
        .sort((a, b) => a.localeCompare(b, undefined, { numeric: true })),
    [imageLevel]
  );

  const activeImage = imageNames.includes(selectedImage)
    ? selectedImage
    : imageNames[0] || "";

  const selectedRows = useMemo(() => {
    return algorithmOrder
      .map((name) =>
        imageLevel.find(
          (row) =>
            row.filename === activeImage &&
            row.algorithm === name
        )
      )
      .filter(Boolean);
  }, [imageLevel, activeImage]);

  const chartData = selectedRows.map((row) => ({
    algorithm: algorithmLabels[row.algorithm] || row.algorithm,
    encryptionMs:
      toNumber(row.mean_encryption_time_seconds) * 1000,
    decryptionMs:
      toNumber(row.mean_decryption_time_seconds) * 1000,
    encryptionThroughput: toNumber(
      row.encryption_throughput_MB_s
    ),
    decryptionThroughput: toNumber(
      row.decryption_throughput_MB_s
    ),
  }));

  const groupedImages = useMemo(() => {
    return imageNames.map((filename) => {
      const rows = imageLevel.filter(
        (row) => row.filename === filename
      );

      const result = { filename };

      algorithmOrder.forEach((algorithm) => {
        const row = rows.find(
          (item) => item.algorithm === algorithm
        );

        const key = algorithmLabels[algorithm];

        result[`${key}_enc`] = row
          ? toNumber(row.mean_encryption_time_seconds) * 1000
          : null;

        result[`${key}_dec`] = row
          ? toNumber(row.mean_decryption_time_seconds) * 1000
          : null;
      });

      return result;
    });
  }, [imageNames, imageLevel]);

  const filteredImages = groupedImages.filter((row) =>
    row.filename.toLowerCase().includes(search.toLowerCase())
  );

  const formatMilliseconds = (value) =>
    value == null ? "—" : `${value.toFixed(4)} ms`;

  const formatThroughput = (value) =>
    value == null ? "—" : `${value.toFixed(2)} MB/s`;

  const getTamperingLabel = (value) => {
    if (value === true || value === "true") return "Rejected";
    if (value === false || value === "false") return "Not rejected";
    if (value == null || value === "") return "Not recorded";
    return String(value);
  };

  return (
    <>
      <section className="stats-grid">
        <StatCard
          icon={Images}
          title="Images Analysed"
          value={imageNames.length}
          description="Individual TIFF images"
          color="blue"
        />

        <StatCard
          icon={Database}
          title="Image-Level Records"
          value={imageLevel.length}
          description="Four algorithm records per image"
          color="purple"
        />

        <StatCard
          icon={Activity}
          title="Algorithms"
          value={algorithmOrder.length}
          description="Individual algorithm measurements"
          color="orange"
        />

        <StatCard
          icon={CheckCircle2}
          title="Trials Per Image"
          value="10"
          description="Recorded for each algorithm"
          color="green"
        />
      </section>

      <section className="content-card explanation-card">
        <Info size={22} />
        <div>
          <h3>How to interpret this page</h3>
          <p>
            Select an image to inspect its individual encryption
            and decryption measurements across all four algorithms.
            The timing charts display milliseconds per operation,
            while throughput charts display MB/s.
          </p>
          <p>
            AES-256-GCM, ChaCha20-Poly1305 and ASCON-AEAD128
            process raw TIFF file bytes using 20 operations per
            trial. Lightweight Image Encryption processes decoded
            pixel arrays using one operation per trial. These are
            different workloads, so the results should not be
            treated as a strictly equivalent performance ranking.
          </p>
        </div>
      </section>

      <section className="content-card">
        <div className="card-heading">
          <div>
            <h3>Select an Image</h3>
            <p>
              Choose one of the {imageNames.length} dataset images
              to view its individual results.
            </p>
          </div>
          <span className="chart-badge">
            {activeImage || "No image selected"}
          </span>
        </div>

        <select
          className="search-input"
          value={activeImage}
          onChange={(event) => setSelectedImage(event.target.value)}
        >
          {imageNames.map((filename) => (
            <option key={filename} value={filename}>
              {filename}
            </option>
          ))}
        </select>

        {selectedRows.length === 0 ? (
          <p className="table-note">
            No image-level records are available.
          </p>
        ) : (
          <>
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Algorithm</th>
                    <th>Workload</th>
                    <th>Encryption time</th>
                    <th>Decryption time</th>
                    <th>Encryption MB/s</th>
                    <th>Decryption MB/s</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedRows.map((row) => (
                    <tr key={row.algorithm}>
                      <td><strong>{row.algorithm}</strong></td>
                      <td>
                        {row.benchmark_group ||
                          (row.algorithm === "Lightweight-Image-Encryption"
                            ? "Decoded pixel arrays"
                            : "Raw TIFF file bytes")}
                      </td>
                      <td>
                        {formatMilliseconds(
                          toNumber(row.mean_encryption_time_seconds) * 1000
                        )}
                      </td>
                      <td>
                        {formatMilliseconds(
                          toNumber(row.mean_decryption_time_seconds) * 1000
                        )}
                      </td>
                      <td>
                        {formatThroughput(
                          toNumber(row.encryption_throughput_MB_s)
                        )}
                      </td>
                      <td>
                        {formatThroughput(
                          toNumber(row.decryption_throughput_MB_s)
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      <ChartCard
        title={`Encryption Time — ${activeImage}`}
        description="Mean encryption time per operation for the selected image, converted from seconds to milliseconds."
      >
        <ImageLevelChart
          data={chartData}
          dataKey="encryptionMs"
          unit="ms"
        />
      </ChartCard>

      <ChartCard
        title={`Decryption Time — ${activeImage}`}
        description="Mean decryption time per operation for the selected image, converted from seconds to milliseconds."
      >
        <ImageLevelChart
          data={chartData}
          dataKey="decryptionMs"
          unit="ms"
        />
      </ChartCard>

      <ChartCard
        title={`Encryption Throughput — ${activeImage}`}
        description="Measured encryption throughput for the selected image."
      >
        <ImageLevelChart
          data={chartData}
          dataKey="encryptionThroughput"
          unit="MB/s"
        />
      </ChartCard>

      <ChartCard
        title={`Decryption Throughput — ${activeImage}`}
        description="Measured decryption throughput for the selected image."
      >
        <ImageLevelChart
          data={chartData}
          dataKey="decryptionThroughput"
          unit="MB/s"
        />
      </ChartCard>

      <section className="content-card">
        <div className="card-heading">
          <div>
            <h3>Verification and Authentication — {activeImage}</h3>
            <p>
              Correctness verification and authentication-related
              measurements for the selected image.
            </p>
          </div>
        </div>

        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>Algorithm</th>
                <th>Verified trials</th>
                <th>Verification</th>
                <th>Authentication</th>
                <th>Tampering result</th>
              </tr>
            </thead>
            <tbody>
              {selectedRows.map((row) => (
                <tr key={row.algorithm}>
                  <td><strong>{row.algorithm}</strong></td>
                  <td>
                    {row.verified_trials ?? "—"} / {row.trials ?? "—"}
                  </td>
                  <td>
                    {toBoolean(row.verification_success)
                      ? "Successful"
                      : "Unsuccessful"}
                  </td>
                  <td>
                    {toBoolean(row.authentication_supported)
                      ? "Supported"
                      : "Not supported"}
                  </td>
                  <td>
                    {getTamperingLabel(row.tampering_rejected)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <p className="table-note">
          Successful reconstruction means the decrypted output
          matched the original input. It does not independently
          establish tamper resistance. Lightweight does not provide
          authenticated tamper detection; its N/A tampering result
          must not be interpreted as a failed or successful tamper test.
        </p>
      </section>

      <section className="content-card">
        <div className="card-heading">
          <div>
            <h3>All Dataset Images — Image-Level Timing</h3>
            <p>
              Search the complete dataset and inspect the mean
              encryption and decryption time for every algorithm.
              Values are shown in milliseconds.
            </p>
          </div>
          <span className="chart-badge">
            {filteredImages.length} / {imageNames.length} Images
          </span>
        </div>

        <input
          className="search-input"
          placeholder="Search image filename, e.g. 4.1.01.tiff"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />

        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th rowSpan="2">Image</th>
                <th colSpan="2">AES-256-GCM</th>
                <th colSpan="2">ChaCha20</th>
                <th colSpan="2">ASCON</th>
                <th colSpan="2">Lightweight</th>
              </tr>
              <tr>
                <th>Enc. ms</th>
                <th>Dec. ms</th>
                <th>Enc. ms</th>
                <th>Dec. ms</th>
                <th>Enc. ms</th>
                <th>Dec. ms</th>
                <th>Enc. ms</th>
                <th>Dec. ms</th>
              </tr>
            </thead>
            <tbody>
              {filteredImages.map((row) => (
                <tr key={row.filename}>
                  <td>
                    <strong>{row.filename}</strong>
                  </td>
                  {[
                    "AES-256-GCM",
                    "ChaCha20",
                    "ASCON",
                    "Lightweight",
                  ].map((key) => (
                    <Fragment key={key}>
  <td>{formatMilliseconds(row[`${key}_enc`])}</td>
  <td>{formatMilliseconds(row[`${key}_dec`])}</td>
</Fragment>
                  ))}
                </tr>
              ))}

              {filteredImages.length === 0 && (
                <tr>
                  <td colSpan="9">No matching images found.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <p className="table-note">
          The Lightweight measurements are based on decoded pixel
          arrays; the other three algorithms use raw TIFF file bytes.
          Do not use this table alone to claim a direct performance
          ranking across the different workloads.
        </p>
      </section>
    </>
  );
}

function ImageLevelChart({ data, dataKey, unit }) {
  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 15, right: 20, left: 10, bottom: 10 }}
        >
          <CartesianGrid
            strokeDasharray="3 3"
            vertical={false}
            stroke="#E8ECF3"
          />
          <XAxis
            dataKey="algorithm"
            tick={{ fill: "#64748B", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            tick={{ fill: "#64748B", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
            label={{
              value: unit,
              angle: -90,
              position: "insideLeft",
            }}
          />
          <Tooltip
            formatter={(value) => [
              `${Number(value).toFixed(6)} ${unit}`,
              "Measured value",
            ]}
          />
          <Bar
            dataKey={dataKey}
            name={`Measurement (${unit})`}
            fill="#2563EB"
            radius={[5, 5, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}


function DatasetPage({ dataset }) {
  const [search, setSearch] = useState("");
  const images = dataset.images || [];

  const filtered = images.filter((image) =>
    image.filename.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <section className="content-card">
      <div className="card-heading">
        <div>
          <h3>Research Dataset</h3>
          <p>
            {dataset.total_images} TIFF images included in the experiments.
          </p>
        </div>
        <span className="chart-badge">
          {dataset.total_images} Images
        </span>
      </div>

      <input
        className="search-input"
        placeholder="Search actual image filenames..."
        value={search}
        onChange={(event) => setSearch(event.target.value)}
      />

      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              <th>Image filename</th>
              <th>Format</th>
              <th>Original size</th>
              <th>Status</th>
              <th>Download</th>
            </tr>
          </thead>

          <tbody>
            {filtered.map((image) => (
              <tr key={image.filename}>
                <td>{image.filename}</td>
                <td>TIFF</td>
                <td>
                  {(image.original_size_bytes / 1024).toFixed(2)} KB
                </td>
                <td>
                  <span className="verified-label">
                    Included in experiments
                  </span>
                </td>
                <td>
                  <a
                    className="dataset-download"
                    href={`${API_BASE_URL}/api/dataset/download/${encodeURIComponent(
                      image.filename
                    )}`}
                    download
                  >
                    <FileDown size={15} />
                    Download
                  </a>
                </td>
              </tr>
            ))}

            {filtered.length === 0 && (
              <tr>
                <td colSpan="5">
                  No matching dataset images found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <p className="table-note">
        Original TIFF images are downloaded directly from the research
        dataset. Downloading does not modify the source images.
      </p>
    </section>
  );
}

function SecurityPage({ algorithms, trials }) {
  const verifiedTrials = algorithms.map((algorithm) => {
    const algorithmTrials = trials.filter(
      (trial) => trial.algorithm === algorithm.name
    );

    const verified = algorithmTrials.filter(
      (trial) => toBoolean(trial.verified)
    ).length;

    return {
      ...algorithm,
      trialCount: algorithmTrials.length,
      verifiedCount: verified,
      rate: algorithmTrials.length
        ? (verified / algorithmTrials.length) * 100
        : 0,
    };
  });

  const ascon = algorithms.find(
    (algorithm) => algorithm.name === "ASCON-AEAD128"
  );

  const lightweight = algorithms.find(
    (algorithm) =>
      algorithm.name === "Lightweight-Image-Encryption"
  );

  return (
    <>
      <section className="stats-grid">
        {verifiedTrials.map((algorithm) => (
          <StatCard
            key={algorithm.name}
            icon={CheckCircle2}
            title={`${algorithm.name} Verification`}
            value={`${algorithm.rate.toFixed(1)}%`}
            description={`${algorithm.verifiedCount} / ${algorithm.trialCount} trial records`}
            color="green"
          />
        ))}

        <StatCard
          icon={ShieldCheck}
          title="ASCON Tampering Test"
          value={ascon?.tamperingTestRecorded ? "Recorded" : "Not recorded"}
          description="Separate tampering test evidence"
          color="blue"
        />
      </section>

      <section className="content-card explanation-card">
        <ShieldCheck size={24} />
        <div>
          <h3>Decryption and reconstruction verification</h3>
          <p>
            Each trial record indicates whether the decrypted output
            matched the original input. Verification rates are
            calculated from the trial-level CSV records. Both Boolean
            and text representations of successful verification are
            supported.
          </p>
          <p>
            Successful reconstruction verifies correctness for the
            tested input. It does not, by itself, prove resistance
            to malicious modification or tampering.
          </p>
        </div>
      </section>

      <section className="content-card explanation-card">
        <Info size={24} />
        <div>
          <h3>Authentication and tampering</h3>
          <p>
            AES-256-GCM, ChaCha20-Poly1305 and ASCON-AEAD128 are
            authenticated encryption constructions. Their
            authentication capability is distinct from the
            reconstruction verification measurements.
          </p>
          <p>
            A separate tampering test was recorded for ASCON-AEAD128.
            This result must not be interpreted as a separate
            tampering test of every algorithm.
          </p>
        </div>
      </section>

      {lightweight && (
        <section className="content-card explanation-card">
          <Info size={24} />
          <div>
            <h3>Lightweight implementation security limitation</h3>
            <p>
              The Lightweight-Image-Encryption implementation does
              not provide an authentication mechanism or authenticated
              tamper detection. Its reconstruction verification
              percentage indicates successful recovery of the
              original image data, not authenticated integrity.
            </p>
          </div>
        </section>
      )}
    </>
  );
}

function MethodologyPage() {
  const steps = [
    [
      "01",
      "Dataset selection",
      "39 TIFF images from the USC-SIPI Miscellaneous dataset were used as the common experimental image collection.",
    ],
    [
      "02",
      "Algorithm implementation",
      "AES-256-GCM and ChaCha20-Poly1305 use Python cryptographic libraries. ASCON-AEAD128 uses a C reference implementation accessed through Python ctypes. The Lightweight implementation processes decoded image pixel arrays.",
    ],
    [
      "03",
      "Repeated experiments",
      "All four implementations used 10 trials per image. AES, ChaCha and ASCON used 20 operations per trial, while Lightweight used one operation per trial.",
    ],
    [
      "04",
      "Performance measurement",
      "Encryption time, decryption time and throughput were measured. Lightweight key-generation and context-initialization times were recorded separately and excluded from its encryption and decryption timings.",
    ],
    [
      "05",
      "Correctness verification",
      "Decrypted outputs were checked against their original input data. Successful reconstruction is reported separately from authentication and tamper resistance.",
    ],
    [
      "06",
      "Comparative analysis",
      "AES, ChaCha and ASCON process raw TIFF file bytes and form the directly comparable benchmark group. Lightweight processes decoded pixel arrays and is reported separately.",
    ],
  ];

  return (
    <>
      <section className="content-card">
        <div className="card-heading">
          <div>
            <h3>Experimental Methodology</h3>
            <p>
              Workflow used in the current image-encryption study.
            </p>
          </div>
        </div>

        <div className="method-list">
          {steps.map(([number, title, description]) => (
            <div className="method-item" key={number}>
              <span>{number}</span>
              <div>
                <strong>{title}</strong>
                <p>{description}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="content-card explanation-card">
        <Info size={22} />
        <div>
          <h3>Experimental limitations and fair comparison</h3>
          <p>
            The three AEAD implementations process raw TIFF file bytes,
            whereas the Lightweight implementation processes decoded
            pixel arrays. The first three use 20 operations per trial;
            Lightweight uses one. Therefore, their timing, throughput
            and size measurements must not be interpreted as a
            strictly apples-to-apples performance ranking.
          </p>
          <p>
            The results describe the tested software implementations
            and their respective execution environments. AES and
            ChaCha use Python cryptographic libraries, while ASCON
            uses a C reference implementation accessed through ctypes.
          </p>
          <p>
            The Lightweight implementation does not provide
            authenticated encryption. Its successful reconstruction
            results do not establish authenticated tamper resistance.
          </p>
        </div>
      </section>
    </>
  );
}

function ReportsPage() {
  const reports = [
    {
      name: "Overall Algorithm Comparison",
      description:
        "Summary comparison of all four experimental implementations, including workload information.",
      reportId: "overall-comparison",
    },
    {
      name: "Per-Image Experimental Results",
      description:
        "Performance measurements for each dataset image.",
      reportId: "per-image",
    },
    {
      name: "AES-256-GCM Trial Results",
      description:
        "Repeated encryption and decryption measurements for AES.",
      reportId: "aes-trials",
    },
    {
      name: "ChaCha20-Poly1305 Trial Results",
      description:
        "Repeated encryption and decryption measurements for ChaCha20.",
      reportId: "chacha-trials",
    },
    {
      name: "ASCON-AEAD128 Trial Results",
      description:
        "Repeated encryption and decryption measurements for ASCON.",
      reportId: "ascon-trials",
    },
    {
      name: "Lightweight Image Encryption Trial Results",
      description:
        "Decoded pixel-array experiment with 10 trials per image and one operation per trial.",
      reportId: "lightweight-trials",
    },
  ];

  return (
    <section className="content-card">
      <div className="card-heading">
        <div>
          <h3>Research Reports</h3>
          <p>
            Download professionally formatted PDF reports generated
            from your experimental results.
          </p>
        </div>
      </div>

      <div className="report-list">
        {reports.map((report) => (
          <ReportItem
            key={report.reportId}
            name={report.name}
            description={report.description}
            reportId={report.reportId}
          />
        ))}
      </div>

      <p className="table-note">
        Reports are generated using the latest available experimental
        CSV data.
      </p>
    </section>
  );
}

function StatCard({ icon: Icon, title, value, description, color }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${color}`}>
        <Icon size={21} />
      </div>
      <p>{title}</p>
      <h2>{value}</h2>
      <span>{description}</span>
    </div>
  );
}

function ChartCard({ title, description, children }) {
  return (
    <section className="content-card chart-card">
      <div className="card-heading">
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
        <span className="chart-badge">Research results</span>
      </div>

      {children}
    </section>
  );
}

function ThroughputChart({
  data,
  onlyEncryption = false,
  onlyDecryption = false,
}) {
  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 15, right: 20, left: 5, bottom: 10 }}
        >
          <CartesianGrid
            strokeDasharray="3 3"
            vertical={false}
            stroke="#E8ECF3"
          />

          <XAxis
            dataKey="name"
            tick={{ fill: "#64748B", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
          />

          <YAxis
            tick={{ fill: "#64748B", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
            label={{
              value: "MB/s",
              angle: -90,
              position: "insideLeft",
            }}
          />

          <Tooltip />
          <Legend />

          {!onlyDecryption && (
            <Bar
              dataKey="encryption"
              name="Encryption"
              fill="#2563EB"
              radius={[5, 5, 0, 0]}
            />
          )}

          {!onlyEncryption && (
            <Bar
              dataKey="decryption"
              name="Decryption"
              fill="#8B5CF6"
              radius={[5, 5, 0, 0]}
            />
          )}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function TimingChart({ data, dataKey }) {
  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 15, right: 20, left: 15, bottom: 10 }}
        >
          <CartesianGrid
            strokeDasharray="3 3"
            vertical={false}
            stroke="#E8ECF3"
          />

          <XAxis
            dataKey="name"
            tick={{ fill: "#64748B", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
          />

          <YAxis
            scale="log"
            domain={["auto", "auto"]}
            allowDataOverflow
            tick={{ fill: "#64748B", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
            tickFormatter={(value) =>
              Number(value).toExponential(0)
            }
          />

          <Tooltip
            formatter={(value) => [
              `${Number(value).toFixed(8)} s`,
              "Time",
            ]}
          />

          <Bar
            dataKey={dataKey}
            name="Time (seconds)"
            fill="#2563EB"
            radius={[5, 5, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function AlgorithmTable({ algorithms }) {
  return (
    <section className="content-card">
      <div className="card-heading">
        <div>
          <h3>Algorithm Results</h3>
          <p>
            Mean performance and experimental configuration across
            the common image dataset.
          </p>
        </div>
      </div>

      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              <th>Algorithm</th>
              <th>Benchmark workload</th>
              <th>Operations / trial</th>
              <th>Encryption (s)</th>
              <th>Decryption (s)</th>
              <th>Encryption MB/s</th>
              <th>Decryption MB/s</th>
              <th>Size difference</th>
              <th>Authentication</th>
              <th>Verification</th>
            </tr>
          </thead>

          <tbody>
            {algorithms.map((algorithm) => (
              <tr key={algorithm.name}>
                <td>
                  <strong>{algorithm.name}</strong>
                </td>

                <td>{algorithm.benchmarkGroup}</td>

                <td>{algorithm.operationsPerTrial || "—"}</td>

                <td>{algorithm.encryption.toFixed(8)}</td>

                <td>{algorithm.decryption.toFixed(8)}</td>

                <td>{algorithm.encThroughput.toFixed(2)}</td>

                <td>{algorithm.decThroughput.toFixed(2)}</td>

                <td>
                  {algorithm.benchmarkGroup === "Raw TIFF file bytes"
                    ? `${algorithm.overhead} bytes`
                    : "Not comparable"}
                </td>

                <td>
                  {algorithm.authenticationSupported
                    ? "Supported"
                    : "Not supported"}
                </td>

                <td>
                  <span className="verified-label">
                    {algorithm.verification.toFixed(1)}%
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="table-note">
        Lightweight uses decoded pixel arrays. Its array-size
        difference is not cryptographic storage overhead and is
        therefore not directly comparable with the AEAD nonce/tag
        overhead values.
      </p>
    </section>
  );
}

function ReportItem({ name, description, reportId }) {
  return (
    <div className="report-item">
      <FileDown size={20} />

      <div className="report-details">
        <strong>{name}</strong>
        <span>{description}</span>
      </div>

      <a
        className="report-download"
        href={`${API_BASE_URL}/api/reports/${reportId}`}
      >
        <FileDown size={16} />
        Download PDF
      </a>
    </div>
  );
}

export default App;
