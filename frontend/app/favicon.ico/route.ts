import { NextResponse } from "next/server";

const SVG_ICON = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
  <rect width="32" height="32" rx="8" fill="#136b58"/>
  <path d="M9 11c3 0 3 10 6 10s3-10 6-10M9 21c3 0 3-10 6-10s3 10 6 10" stroke="#ffffff" stroke-width="2.2" fill="none" stroke-linecap="round"/>
</svg>`;

export function GET() {
  return new NextResponse(SVG_ICON, {
    status: 200,
    headers: {
      "Content-Type": "image/svg+xml",
      "Cache-Control": "public, max-age=86400",
    },
  });
}
