import { createName } from "./utility";

const MyComponent = () => {
  return <div>{createName("John", "Doe")}</div>;
};

export default MyComponent;
