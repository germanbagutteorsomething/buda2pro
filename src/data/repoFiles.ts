import JSZip from "jszip";

import workflowRelease from "../../linux-repo/.github/workflows/release-appimage.yml?raw";
import gitignoreFile from "../../linux-repo/.gitignore?raw";
import licenseFile from "../../linux-repo/LICENSE?raw";
import readmeFile from "../../linux-repo/README.md?raw";
import pyprojectFile from "../../linux-repo/pyproject.toml?raw";
import initPy from "../../linux-repo/cmf_buds_desktop/__init__.py?raw";
import mainPy from "../../linux-repo/cmf_buds_desktop/__main__.py?raw";
import appPy from "../../linux-repo/cmf_buds_desktop/app.py?raw";
import bluezPy from "../../linux-repo/cmf_buds_desktop/bluez.py?raw";
import protocolPy from "../../linux-repo/cmf_buds_desktop/protocol.py?raw";
import trayPy from "../../linux-repo/cmf_buds_desktop/tray.py?raw";
import windowPy from "../../linux-repo/cmf_buds_desktop/window.py?raw";
import desktopFile from "../../linux-repo/data/io.github.cmfbuds.Controller.desktop?raw";
import metainfoXml from "../../linux-repo/data/io.github.cmfbuds.Controller.metainfo.xml?raw";
import gschemaXml from "../../linux-repo/data/io.github.cmfbuds.Controller.gschema.xml?raw";
import appIconSvg from "../../linux-repo/data/icons/hicolor/scalable/apps/io.github.cmfbuds.Controller.svg?raw";
import trayIconSvg from "../../linux-repo/data/icons/hicolor/scalable/status/cmf-buds-tray-symbolic.svg?raw";
import appRunSh from "../../linux-repo/packaging/appimage/AppRun?raw";
import buildAppImageSh from "../../linux-repo/packaging/appimage/build-appimage.sh?raw";
import archPkgbuild from "../../linux-repo/packaging/arch/PKGBUILD?raw";
import archSrcinfo from "../../linux-repo/packaging/arch/.SRCINFO?raw";

export interface RepoFile {
  path: string;
  category: "app" | "packaging" | "data" | "docs";
  executable?: boolean;
  content: string;
}

export const REPO_FILES: RepoFile[] = [
  { path: "README.md", category: "docs", content: readmeFile },
  { path: "LICENSE", category: "docs", content: licenseFile },
  { path: "pyproject.toml", category: "packaging", content: pyprojectFile },
  { path: ".gitignore", category: "docs", content: gitignoreFile },
  {
    path: ".github/workflows/release-appimage.yml",
    category: "packaging",
    content: workflowRelease,
  },
  {
    path: "packaging/arch/PKGBUILD",
    category: "packaging",
    content: archPkgbuild,
  },
  {
    path: "packaging/arch/.SRCINFO",
    category: "packaging",
    content: archSrcinfo,
  },
  {
    path: "packaging/appimage/AppRun",
    category: "packaging",
    executable: true,
    content: appRunSh,
  },
  {
    path: "packaging/appimage/build-appimage.sh",
    category: "packaging",
    executable: true,
    content: buildAppImageSh,
  },
  { path: "cmf_buds_desktop/__init__.py", category: "app", content: initPy },
  { path: "cmf_buds_desktop/__main__.py", category: "app", content: mainPy },
  { path: "cmf_buds_desktop/app.py", category: "app", content: appPy },
  { path: "cmf_buds_desktop/protocol.py", category: "app", content: protocolPy },
  { path: "cmf_buds_desktop/bluez.py", category: "app", content: bluezPy },
  { path: "cmf_buds_desktop/tray.py", category: "app", content: trayPy },
  { path: "cmf_buds_desktop/window.py", category: "app", content: windowPy },
  {
    path: "data/io.github.cmfbuds.Controller.desktop",
    category: "data",
    content: desktopFile,
  },
  {
    path: "data/io.github.cmfbuds.Controller.metainfo.xml",
    category: "data",
    content: metainfoXml,
  },
  {
    path: "data/io.github.cmfbuds.Controller.gschema.xml",
    category: "data",
    content: gschemaXml,
  },
  {
    path: "data/icons/hicolor/scalable/apps/io.github.cmfbuds.Controller.svg",
    category: "data",
    content: appIconSvg,
  },
  {
    path: "data/icons/hicolor/scalable/status/cmf-buds-tray-symbolic.svg",
    category: "data",
    content: trayIconSvg,
  },
];

export async function downloadRepoZip(): Promise<void> {
  const zip = new JSZip();
  const root = zip.folder("cmf-buds-desktop");
  if (!root) return;

  for (const file of REPO_FILES) {
    root.file(file.path, file.content, {
      unixPermissions: file.executable ? "755" : "644",
    });
  }

  const blob = await zip.generateAsync({
    type: "blob",
    platform: "UNIX",
  });

  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "cmf-buds-desktop-linux-gtk4.zip";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
