/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { SimulatorView } from "./components/SimulatorView";
import { ResearchView } from "./components/ResearchView";
import { RepoExplorerView } from "./components/RepoExplorerView";
import { downloadRepoZip } from "./data/repoFiles";

type ViewTab = "simulator" | "research" | "repository";

export default function App() {
  const [tab, setTab] = useState<ViewTab>("simulator");
  const [dark, setDark] = useState<boolean>(false);

  useEffect(() => {
    const root = document.documentElement;
    if (dark) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [dark]);

  return (
    <div className="min-h-screen bg-[#F6F5F4] dark:bg-[#141416] text-neutral-900 dark:text-neutral-100 transition-colors">
      {/* 3-Zone Top Bar Contract */}
      <header className="border-b border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1C1C1F]">
        <div className="max-w-[1320px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-8">
          {/* Zone 1: Single text element wordmark */}
          <a
            href="#simulator"
            onClick={(e) => {
              e.preventDefault();
              setTab("simulator");
            }}
            className="text-lg font-bold tracking-tight text-neutral-900 dark:text-white whitespace-nowrap shrink-0"
          >
            CMF Buds Desktop
          </a>

          {/* Zone 2: Clean single-line text nav links */}
          <nav className="flex items-center gap-6 text-sm font-medium">
            {(
              [
                ["simulator", "Desktop Simulator"],
                ["research", "Protocol & Research"],
                ["repository", "Repository & CI"],
              ] as [ViewTab, string][]
            ).map(([key, label]) => {
              const active = tab === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setTab(key)}
                  className={`py-1 border-b-2 transition-colors whitespace-nowrap shrink-0 ${
                    active
                      ? "border-[#EA580C] text-neutral-900 dark:text-white"
                      : "border-transparent text-neutral-600 dark:text-neutral-400 hover:text-neutral-900 dark:hover:text-neutral-100"
                  }`}
                >
                  {label}
                </button>
              );
            })}
          </nav>

          {/* Zone 3: 1 Primary Action */}
          <div className="shrink-0">
            <button
              type="button"
              onClick={() => void downloadRepoZip()}
              className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold text-white bg-[#EA580C] hover:bg-[#DC4A05] rounded-lg transition-colors whitespace-nowrap shrink-0"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download Repo ZIP</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content Container */}
      <main className="max-w-[1320px] mx-auto px-4 sm:px-6 py-8">
        {tab === "simulator" && (
          <SimulatorView dark={dark} onToggleDark={() => setDark((d) => !d)} />
        )}
        {tab === "research" && <ResearchView />}
        {tab === "repository" && <RepoExplorerView />}
      </main>
    </div>
  );
}
