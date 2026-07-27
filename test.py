import os

def record_all_files_in_directories(directories, output_file="data.txt"):
    with open(output_file, "w", encoding="utf-8") as out:
        for directory in directories:
            # Check if the directory exists
            if not os.path.exists(directory):
                print(f"Skipping: {directory} (Directory does not exist)")
                continue
            
            print(f"Processing directory: {directory}")
            
            # List everything inside the directory
            try:
                for filename in os.listdir(directory):
                    file_path = os.path.join(directory, filename)
                    
                    # Make sure it's a file and not a sub-folder
                    if os.path.isfile(file_path):
                        # Skip the output file itself if it happens to be in the same folder
                        if filename == os.path.basename(output_file):
                            continue
                            
                        try:
                            with open(file_path, "r", encoding="utf-8") as f:
                                content = f.read()
                            
                            # Write to data.txt in the requested format
                            out.write(f"{filename}:\n")
                            out.write(f"{content}\n")
                            out.write("\n" + "="*40 + "\n\n") # Visual separator between different files
                            
                        except Exception as e:
                            # This handles files that can't be read as text (like images, PDFs, etc.)
                            print(f"Skipping {filename}: Could not read as text. ({e})")
            except Exception as e:
                print(f"Error accessing directory {directory}: {e}")

def append_single_file(file_to_append, output_file="data.txt"):
    """
    Appends a specific file's name and content to the end of the output file.
    """
    # Check if the file to append actually exists
    if not os.path.isfile(file_to_append):
        print(f"Error: The file '{file_to_append}' does not exist.")
        return

    filename = os.path.basename(file_to_append)
    
    try:
        # Open the target file to read its contents
        with open(file_to_append, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Open data.txt in "a" (append) mode
        with open(output_file, "a", encoding="utf-8") as out:
            out.write(f"{filename}:\n")
            out.write(f"{content}\n")
            out.write("\n" + "="*40 + "\n\n")
            
        print(f"Successfully appended {filename} to {output_file}.")
        
    except Exception as e:
        print(f"Error appending {filename}: {e}")

# --- Example Usage ---
if __name__ == "__main__":
    # List the directories you want to scrape files from
    save_seperatly = False

    if save_seperatly:
            
        search_dirs = [
        
            "./static/js/", 
            "./static/css/",
        ]
        #     
        record_all_files_in_directories(search_dirs, output_file="static.txt")
        search_dirs = [
            
                "./templates/", 
            ]
        record_all_files_in_directories(search_dirs, output_file="templates.txt")
        print("Done! Check data.txt for the results.")
        # Assuming data.txt already has the directory contents...
    else:
        search_dirs = [
        
            "./static/js/", 
            "./static/css/",
            "./templates/", 
        ]
        #     
        record_all_files_in_directories(search_dirs, output_file="content.txt")
        append_single_file("app.py", output_file="content.txt")