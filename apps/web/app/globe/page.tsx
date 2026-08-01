import type { Metadata } from "next";

import { GlobeWorkspace } from "@/components/globe/GlobeWorkspace";

export const metadata: Metadata = {
  title: "Globe",
  description:
    "Interactive 3D globe of publicly reported conflict events, with confidence and location uncertainty shown for every marker.",
};

export default function GlobePage() {
  return <GlobeWorkspace />;
}
