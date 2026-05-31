import { ImageResponse } from "next/og";

export const size = {
  width: 32,
  height: 32,
};

export const contentType = "image/png";

export default function Icon() {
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
          borderRadius: 8,
        }}
      >
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "flex-start",
            gap: 5,
          }}
        >
          <div
            style={{
              width: 18,
              height: 3,
              background: "#ffffff",
              borderRadius: 2,
            }}
          />
          <div
            style={{
              width: 11,
              height: 3,
              background: "rgba(255,255,255,0.75)",
              borderRadius: 2,
              marginLeft: 7,
            }}
          />
          <div
            style={{
              width: 18,
              height: 3,
              background: "#ffffff",
              borderRadius: 2,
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
