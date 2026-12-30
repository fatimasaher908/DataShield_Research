import { useEffect, useMemo, useState } from "react";
import {
  LayoutDashboard,
  ChartColumn,
  Gauge,
  Images,
  ShieldCheck,
  BookOpen,
  FileDown,
  Bell,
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
  { name: "Dataset Analysis", icon: Images },
  { name: "Security Verification", icon: ShieldCheck },
  { name: "Methodology", icon: BookOpen },
  { name: "Reports", icon: FileDown },
];

function formatAlgorithms(summary = []) {
  return summary.map((item) => ({
    name: item.algorithm,
    encryption: Number(item.mean_encryption_time_seconds),
    decryption: Number(item.mean_decryption_time_seconds),
    encThroughput: Number(item.mean_encryption_throughput_MB_s),
    decThroughput: Number(item.mean_decryption_throughput_MB_s),
    overhead: Number(item.mean_overhead_bytes),
    verification: Number(item.verification_rate_percent),
    verified: Number(item.verified_measurements),
    total: Number(item.total_measurements),
    images: Number(item.common_images),
    trialsPerImage: Number(item.average_measurements_per_image),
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

  const dataset = dashboardData?.dataset || { total_images: 0, images: [] };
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
                className={`nav-item ${activePage === item.name ? "active" : ""}`}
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
              {loading ? "Loading results" : error ? "Connection issue" : "Live CSV data"}
            </span>
            <button className="icon-button" aria-label="Refresh research data" onClick={loadDashboard}>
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
                Performance evaluation of lightweight and conventional image encryption algorithms.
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
              <p>Check that FastAPI is running at http://127.0.0.1:8000.</p>
              <button className="nav-item active" onClick={loadDashboard}>
                <RefreshCw size={17} /> Try again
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
                />
              )}

              {activePage === "Algorithm Comparison" && (
                <ComparisonPage
                  algorithms={algorithms}
                  throughputData={throughputData}
                />
              )}

              {activePage === "Performance Analysis" && (
                <PerformancePage
                  algorithms={algorithms}
                  timingData={timingData}
                />
              )}

              {activePage === "Dataset Analysis" && <DatasetPage dataset={dataset} />}

              {activePage === "Security Verification" && (
                <SecurityPage algorithms={algorithms} trials={dashboardData.trials || []} />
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

function OverviewPage({ algorithms, dataset, throughputData }) {
  const totalVerified = algorithms.reduce((sum, item) => sum + item.verified, 0);
  const totalRecords = algorithms.reduce((sum, item) => sum + item.total, 0);
  const overallRate = totalRecords ? (totalVerified / totalRecords) * 100 : 0;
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
          description="Encryption algorithms"
          color="purple"
        />
        <StatCard
          icon={Activity}
          title="Trials Per Image"
          value={trialsPerImage}
          description="Measurements per image and algorithm"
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
        title="Algorithm Throughput Comparison"
        description="Encryption and decryption throughput measured in MB/s."
      >
        <ThroughputChart data={throughputData} />
      </ChartCard>

      <AlgorithmTable algorithms={algorithms} />
    </>
  );
}

function ComparisonPage({ algorithms, throughputData }) {
  const fastestEncryption = [...algorithms].sort((a, b) => a.encryption - b.encryption)[0];
  const fastestDecryption = [...algorithms].sort((a, b) => a.decryption - b.decryption)[0];
  const highestThroughput = [...algorithms].sort((a, b) => b.encThroughput - a.encThroughput)[0];
  const overallRate = algorithms.length
    ? algorithms.reduce((sum, item) => sum + item.verification, 0) / algorithms.length
    : 0;

  return (
    <>
      <section className="stats-grid">
        <StatCard
          icon={Zap}
          title="Fastest Encryption"
          value={fastestEncryption?.name || "—"}
          description={fastestEncryption ? `${fastestEncryption.encryption.toFixed(8)} seconds` : "No data"}
          color="blue"
        />
        <StatCard
          icon={Clock}
          title="Fastest Decryption"
          value={fastestDecryption?.name || "—"}
          description={fastestDecryption ? `${fastestDecryption.decryption.toFixed(8)} seconds` : "No data"}
          color="purple"
        />
        <StatCard
          icon={Activity}
          title="Highest Throughput"
          value={highestThroughput ? highestThroughput.encThroughput.toFixed(2) : "—"}
          description={highestThroughput ? `${highestThroughput.name} · MB/s encryption` : "No data"}
          color="orange"
        />
        <StatCard
          icon={ShieldCheck}
          title="Average Verification"
          value={`${overallRate.toFixed(1)}%`}
          description="Mean algorithm verification rate"
          color="green"
        />
      </section>

      <ChartCard
        title="Encryption Throughput"
        description="Higher throughput indicates more data processed per second."
      >
        <ThroughputChart data={throughputData} onlyEncryption />
      </ChartCard>

      <ChartCard
        title="Decryption Throughput"
        description="Comparison of measured decryption throughput."
      >
        <ThroughputChart data={throughputData} onlyDecryption />
      </ChartCard>

      <AlgorithmTable algorithms={algorithms} />
    </>
  );
}

function PerformancePage({ algorithms, timingData }) {
  const fastestEncryption = [...algorithms].sort((a, b) => a.encryption - b.encryption)[0];
  const fastestDecryption = [...algorithms].sort((a, b) => a.decryption - b.decryption)[0];

  return (
    <>
      <section className="stats-grid">
        <StatCard
          icon={Clock}
          title="Lowest Encryption Time"
          value={fastestEncryption ? `${fastestEncryption.encryption.toFixed(8)} s` : "—"}
          description={fastestEncryption?.name || "No data"}
          color="blue"
        />
        <StatCard
          icon={Clock}
          title="Lowest Decryption Time"
          value={fastestDecryption ? `${fastestDecryption.decryption.toFixed(8)} s` : "—"}
          description={fastestDecryption?.name || "No data"}
          color="purple"
        />
        <StatCard
          icon={HardDrive}
          title="AES / ChaCha Overhead"
          value="28 bytes"
          description="Nonce + authentication tag"
          color="orange"
        />
        <StatCard
          icon={Database}
          title="ASCON Overhead"
          value="32 bytes"
          description="Nonce + authentication tag"
          color="green"
        />
      </section>

      <ChartCard
        title="Average Encryption Time"
        description="Mean encryption time per operation, in seconds. Logarithmic scale is used to show all algorithms clearly."
      >
        <TimingChart data={timingData} dataKey="encryption" />
      </ChartCard>

      <ChartCard
        title="Average Decryption Time"
        description="Mean decryption time per operation, in seconds. Logarithmic scale is used to show all algorithms clearly."
      >
        <TimingChart data={timingData} dataKey="decryption" />
      </ChartCard>

      <section className="content-card explanation-card">
        <Info size={20} />
        <div>
          <h3>Understanding the measurements</h3>
          <p>
            Throughput represents the amount of image data processed per second.
            Encryption and decryption times represent average measured time per operation.
            These results describe the implementations tested in this environment.
            The timing charts use a logarithmic axis because the measured times differ substantially.
          </p>
        </div>
      </section>
    </>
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
          <p>{dataset.total_images} TIFF images included in the experiments.</p>
        </div>
        <span className="chart-badge">{dataset.total_images} Images</span>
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
                    Included in comparison
                  </span>
                </td>
                <td>
                  <a
                    className="dataset-download"
                    href={`http://127.0.0.1:8000/api/dataset/download/${encodeURIComponent(image.filename)}`}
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
                <td colSpan="5">No matching dataset images found.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <p className="table-note">
        Original TIFF images are downloaded directly from the research dataset.
        Downloading does not modify the source images.
      </p>
    </section>
  );
}


function SecurityPage({ algorithms, trials }) {
  const verifiedTrials = algorithms.map((algorithm) => {
    const algorithmTrials = trials.filter((trial) => trial.algorithm === algorithm.name);
    const verified = algorithmTrials.filter((trial) => trial.verified === true).length;

    return {
      ...algorithm,
      trialCount: algorithmTrials.length,
      verifiedCount: verified,
      rate: algorithmTrials.length ? (verified / algorithmTrials.length) * 100 : 0,
    };
  });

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
          title="Tampering Tests"
          value="Recorded"
          description="ASCON tampering test recorded separately"
          color="blue"
        />
      </section>

      <section className="content-card explanation-card">
        <ShieldCheck size={24} />
        <div>
          <h3>Decryption verification</h3>
          <p>
            Each trial record indicates whether the decrypted output matched the
            original input. The verification rates above are calculated from the
            trial-level CSV records.
          </p>
        </div>
      </section>

      <section className="content-card explanation-card">
        <Info size={24} />
        <div>
          <h3>Authentication and tampering</h3>
          <p>
            AES-GCM, ChaCha20-Poly1305 and ASCON-AEAD128 are authenticated
            encryption constructions. Individual tampering-test evidence should
            be reported separately from successful decryption verification.
            The recorded ASCON tampering test is not represented as a test of all three algorithms.
          </p>
        </div>
      </section>
    </>
  );
}

function MethodologyPage() {
  const steps = [
    ["01", "Dataset selection", "39 TIFF images were used as the common experimental dataset."],
    ["02", "Algorithm implementation", "AES-256-GCM and ChaCha20-Poly1305 use Python cryptographic libraries. ASCON-AEAD128 uses a C reference implementation accessed through ctypes."],
    ["03", "Repeated experiments", "10 trials per image, with 20 encryption and 20 decryption operations per trial."],
    ["04", "Performance measurement", "Encryption time, decryption time and throughput were recorded."],
    ["05", "Correctness verification", "Decrypted outputs were checked against original image data."],
    ["06", "Comparative analysis", "Measurements were aggregated across the common dataset for comparison."],
  ];

  return (
    <section className="content-card">
      <div className="card-heading">
        <div>
          <h3>Experimental Methodology</h3>
          <p>Workflow used in the current image-encryption study.</p>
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
  );
}


function ReportsPage() {
  const reports = [
    {
      name: "Overall Algorithm Comparison",
      description: "Summary comparison of all three encryption algorithms.",
      reportId: "overall-comparison",
    },
    {
      name: "Per-Image Experimental Results",
      description: "Performance measurements for each dataset image.",
      reportId: "per-image",
    },
    {
      name: "AES-256-GCM Trial Results",
      description: "Repeated encryption and decryption measurements for AES.",
      reportId: "aes-trials",
    },
    {
      name: "ChaCha20-Poly1305 Trial Results",
      description: "Repeated encryption and decryption measurements for ChaCha20.",
      reportId: "chacha-trials",
    },
    {
      name: "ASCON-AEAD128 Trial Results",
      description: "Repeated encryption and decryption measurements for ASCON.",
      reportId: "ascon-trials",
    },
  ];

  return (
    <section className="content-card">
      <div className="card-heading">
        <div>
          <h3>Research Reports</h3>
          <p>
            Download professionally formatted PDF reports generated from
            your experimental results.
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
        Reports are generated using the latest available experimental CSV data.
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

function ThroughputChart({ data, onlyEncryption = false, onlyDecryption = false }) {
  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 15, right: 20, left: 5, bottom: 10 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E8ECF3" />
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
            label={{ value: "MB/s", angle: -90, position: "insideLeft" }}
          />
          <Tooltip />
          <Legend />
          {!onlyDecryption && (
            <Bar dataKey="encryption" name="Encryption" fill="#2563EB" radius={[5, 5, 0, 0]} />
          )}
          {!onlyEncryption && (
            <Bar dataKey="decryption" name="Decryption" fill="#8B5CF6" radius={[5, 5, 0, 0]} />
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
        <BarChart data={data} margin={{ top: 15, right: 20, left: 15, bottom: 10 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E8ECF3" />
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
            tickFormatter={(value) => Number(value).toExponential(0)}
          />
          <Tooltip formatter={(value) => [`${Number(value).toFixed(8)} s`, "Time"]} />
          <Bar dataKey={dataKey} name="Time (seconds)" fill="#2563EB" radius={[5, 5, 0, 0]} />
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
          <p>Mean performance across the common image dataset.</p>
        </div>
      </div>

      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              <th>Algorithm</th>
              <th>Encryption (s)</th>
              <th>Decryption (s)</th>
              <th>Encryption MB/s</th>
              <th>Decryption MB/s</th>
              <th>Overhead</th>
              <th>Verification</th>
            </tr>
          </thead>
          <tbody>
            {algorithms.map((algorithm) => (
              <tr key={algorithm.name}>
                <td><strong>{algorithm.name}</strong></td>
                <td>{algorithm.encryption.toFixed(8)}</td>
                <td>{algorithm.decryption.toFixed(8)}</td>
                <td>{algorithm.encThroughput.toFixed(2)}</td>
                <td>{algorithm.decThroughput.toFixed(2)}</td>
                <td>{algorithm.overhead} bytes</td>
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
        href={`http://127.0.0.1:8000/api/reports/${reportId}`}
      >
        <FileDown size={16} />
        Download PDF
      </a>
    </div>
  );
}


export default App;
