export function Footer() {
  return (
    <footer className="bg-white border-t border-gray-200 py-4 mt-auto">
      <div className="container mx-auto px-4 text-center">
        <p className="text-sm text-muted-foreground font-medium">
          &copy; {new Date().getFullYear()} Tata Motors – Self Development Centre. All Rights Reserved.
        </p>
      </div>
    </footer>
  );
}
