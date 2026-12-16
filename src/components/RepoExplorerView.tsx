import React, { useMemo, useState } from "react";
import { Check, Copy, Download, FileCode, FolderTree, Terminal } from "lucide-react";
import { downloadRepoZip, REPO_FILES, type RepoFile } from "../data/repoFiles";

type CategoryFilter = "all" | RepoFile["category"];

const QUICKSTART_COMMANDS = `unzip cmf-buds-desktop-linux-gtk4.zip
cd cmf-buds-desktop

# Option 1: Interactive Setup & Diagnostics Helper (Debian / Ubuntu / Arch / Fedora)
chmod +x scripts/setup-helper.sh
./scripts/setup-helper.sh

# Option 2A: Build & install .deb on Debian 12/13 or Ubuntu 22.04/24.04
./packaging/deb/build-deb.sh 1.0.0
sudo apt install -y ./cmf-buds-desktop_1.0.0_all.deb

# Option 2B: Build & install native package on Arch Linux
cd packaging/arch && makepkg -si && cd ../..

# Option 3: Sync to GitHub & trigger Debian 12 + Ubuntu + Arch CI & Release
git init
git add .
git commit -m "Initial CMF Buds Desktop GTK4/Libadwaita release"
git branch -M main
git remote add origin https://github.com/germanbagutteorsomething/buda2pro.git
git push -u origin main

git tag v1.0.0
git push origin v1.0.0`;

export const RepoExplorerView: React.FC = () => {
  const [filter, setFilter] = useState<CategoryFilter>("all");
  const [selectedPath, setSelectedPath] = useState<string>(
    "scripts/setup-helper.sh"
  );
  const [copiedFile, setCopiedFile] = useState<boolean>(false);
  const [copiedCmd, setCopiedCmd] = useState<boolean>(false);

  const visibleFiles = useMemo(() => {
    if (filter === "all") return REPO_FILES;
    return REPO_FILES.filter((f) => f.category === filter);
  }, [filter]);

  const activeFile = useMemo(
    () =>
      REPO_FILES.find((f) => f.path === selectedPath) ??
      visibleFiles[0] ??
      REPO_FILES[0],
    [selectedPath, visibleFiles]
  );

  const lineCount = useMemo(
    () => activeFile.content.split("\n").length,
    [activeFile]
  );

  const copyContent = async (text: string, which: "file" | "cmd") => {
    try {
      await navigator.clipboard.writeText(text);
      if (which === "file") {
        setCopiedFile(true);
        setTimeout(() => setCopiedFile(false), 1800);
      } else {
        setCopiedCmd(true);
        setTimeout(() => setCopiedCmd(false), 1800);
      }
    } catch {
      // Clipboard may be blocked in restricted iframes
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-neutral-200 dark:border-neutral-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
            GitHub Repository, .deb / Arch Packaging & Setup Helper
          </h1>
          <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-0.5">
            {REPO_FILES.length} source, Debian .deb, Arch PKGBUILD, setup helper, and GitHub Actions files ready to push.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void downloadRepoZip()}
          className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg bg-[#EA580C] hover:bg-[#DC4A05] text-white transition-colors whitespace-nowrap shrink-0"
        >
          <Download className="w-3.5 h-3.5" />
          <span>Download Repo ZIP</span>
        </button>
      </div>

      {/* Category Filter Tabs */}
      <div className="flex flex-wrap items-center gap-1 p-1 rounded-lg bg-neutral-100 dark:bg-neutral-800 w-fit">
        {(
          [
            ["all", "All Files"],
            ["app", "Python GTK4 App"],
            ["packaging", ".deb, Arch & CI"],
            ["data", "Desktop & Icons"],
          ] as [CategoryFilter, string][]
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setFilter(key)}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 ${
              filter === key
                ? "bg-white dark:bg-[#2C2C2E] text-neutral-900 dark:text-neutral-100 shadow-xs"
                : "text-neutral-600 dark:text-neutral-300 hover:text-neutral-900 dark:hover:text-white"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* File Tree + Code Viewer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-4 rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] overflow-hidden">
          <div className="flex items-center gap-2 px-4 py-3 border-b border-neutral-200 dark:border-neutral-800 text-xs font-semibold text-neutral-700 dark:text-neutral-200">
            <FolderTree className="w-3.5 h-3.5 text-[#EA580C]" />
            <span>cmf-buds-desktop/</span>
          </div>
          <div className="divide-y divide-neutral-100 dark:divide-neutral-800/70 max-h-[540px] overflow-y-auto">
            {visibleFiles.map((file) => {
              const selected = file.path === activeFile.path;
              const lines = file.content.split("\n").length;
              return (
                <button
                  key={file.path}
                  type="button"
                  onClick={() => setSelectedPath(file.path)}
                  className={`w-full flex items-center justify-between gap-2 px-4 py-2.5 text-left text-xs transition-colors ${
                    selected
                      ? "bg-[#EA580C]/10 text-[#EA580C] font-semibold"
                      : "text-neutral-700 dark:text-neutral-300 hover:bg-neutral-50 dark:hover:bg-neutral-800/50"
                  }`}
                >
                  <span className="inline-flex items-center gap-2 truncate font-mono">
                    <FileCode className="w-3.5 h-3.5 shrink-0 opacity-70" />
                    <span className="truncate">{file.path}</span>
                  </span>
                  <span className="font-mono tabular-nums text-[11px] text-neutral-400 shrink-0">
                    {lines}L
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="lg:col-span-8 rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] overflow-hidden">
          <div className="flex items-center justify-between gap-4 px-4 py-3 border-b border-neutral-200 dark:border-neutral-800">
            <div className="flex items-center gap-2 min-w-0">
              <span className="font-mono text-xs font-semibold text-neutral-900 dark:text-neutral-100 truncate">
                {activeFile.path}
              </span>
              <span className="text-xs text-neutral-400 font-mono tabular-nums shrink-0">
                · {lineCount} lines
                {activeFile.executable ? " · chmod +x" : ""}
              </span>
            </div>
            <button
              type="button"
              onClick={() => void copyContent(activeFile.content, "file")}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md border border-neutral-200 dark:border-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors shrink-0"
            >
              {copiedFile ? (
                <Check className="w-3.5 h-3.5 text-emerald-600" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
              <span>{copiedFile ? "Copied" : "Copy"}</span>
            </button>
          </div>
          <pre className="p-4 text-xs font-mono text-neutral-800 dark:text-neutral-200 overflow-x-auto max-h-[540px] leading-relaxed bg-neutral-50/70 dark:bg-[#161618]">
            <code>{activeFile.content}</code>
          </pre>
        </div>
      </div>

      {/* GitHub Sync & Automated Release Commands */}
      <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#1E1E20] overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-neutral-200 dark:border-neutral-800">
          <div className="flex items-center gap-2 text-xs font-semibold text-neutral-900 dark:text-neutral-100">
            <Terminal className="w-3.5 h-3.5 text-[#EA580C]" />
            <span>Sync to GitHub & Trigger Automated AppImage Release</span>
          </div>
          <button
            type="button"
            onClick={() => void copyContent(QUICKSTART_COMMANDS, "cmd")}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md border border-neutral-200 dark:border-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
          >
            {copiedCmd ? (
              <Check className="w-3.5 h-3.5 text-emerald-600" />
            ) : (
              <Copy className="w-3.5 h-3.5" />
            )}
            <span>{copiedCmd ? "Copied" : "Copy Commands"}</span>
          </button>
        </div>
        <pre className="p-4 text-xs font-mono text-neutral-800 dark:text-neutral-200 overflow-x-auto leading-relaxed bg-neutral-50/70 dark:bg-[#161618]">
          <code>{QUICKSTART_COMMANDS}</code>
        </pre>
      </div>
    </div>
  );
};
