import { ImageResponse } from "next/og";

export const size = {
  width: 180,
  height: 180,
};

export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "#7c3aed",
          borderRadius: 36,
        }}
      >
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "flex-start",
            gap: 14,
          }}
        >
          <div
            style={{
              width: 72,
              height: 10,
              background: "#ffffff",
              borderRadius: 5,
            }}
          />
          <div
            style={{
              width: 44,
              height: 10,
              background: "rgba(255,255,255,0.75)",
              borderRadius: 5,
              marginLeft: 28,
            }}
          />
          <div
            style={{
              width: 72,
              height: 10,
              background: "#ffffff",
              borderRadius: 5,
            }}
          />
        </div>
      </div>
    ),
    {
      ...size,
    },
  );
}
