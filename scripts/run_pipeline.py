import download_data
import extract_attendance
import clean_data
import merge_data
import feature_engineering
import validate_data


if __name__=="__main__":
    for step in (download_data,extract_attendance,clean_data,merge_data,feature_engineering,validate_data):
        print(step.__name__,flush=True)
        step.main()

