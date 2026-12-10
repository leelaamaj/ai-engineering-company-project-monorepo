/** @type {import('jest').Config} */
const config = {
  testEnvironment: "node",
  testMatch: ["<rootDir>/__tests__/**/*.test.ts"],
  transform: {
    "^.+\\.ts$": ["ts-jest", {
      tsconfig: { module: "CommonJS", moduleResolution: "Node", target: "ES2022" },
    }],
  },
  collectCoverageFrom: ["src/lib/candidate-form.ts", "src/lib/pipeline.ts"],
  coverageDirectory: "coverage",
};

export default config;
