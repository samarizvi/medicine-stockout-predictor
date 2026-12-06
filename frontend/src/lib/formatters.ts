export function formatQuantity(value: number): string {
  return new Intl.NumberFormat("en-IN").format(value);
}

export function statusClass(status: string): string {
  return status.toLowerCase().replace(/ /g, "-");
}
